#!/usr/bin/env python3
"""Dois laboratórios efêmeros para o sandbox da Escola da Nuvem."""
import argparse
import datetime
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import select
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent
REPORT = BASE / "resultado-local.txt"
TAG = "edn-lab-" + secrets.token_hex(8)


def log(msg):
    print(msg, flush=True)
    with REPORT.open("a", encoding="utf-8") as out:
        out.write(msg + "\n")


def aws(service, action, *args):
    # Nunca registrar a saída completa do STS nem mensagens contendo ARNs.
    p = subprocess.run(["aws", service, action, *args, "--region", region, "--output", "json",
                        "--cli-connect-timeout", "8", "--cli-read-timeout", "25"],
                       capture_output=True, text=True, env=dict(os.environ, AWS_PAGER="",
                       AWS_CLI_AUTO_PROMPT="off", AWS_MAX_ATTEMPTS="3"))
    if p.returncode:
        code = re.search(r"An error occurred \(([\w.-]+)\)", p.stderr)
        reason = code[1] if code else "verifique AWS CLI, rede e credenciais temporárias"
        raise RuntimeError(f"{service} {action} | {reason}")
    return json.loads(p.stdout or "{}")


def backup(cleanup):
    name = TAG
    key = "backup/config.json"
    args = ["--bucket", name]
    if region != "us-east-1":
        args += ["--create-bucket-configuration", "LocationConstraint=" + region]
    aws("s3api", "create-bucket", *args)
    cleanup.append(("bucket", lambda: aws("s3api", "delete-bucket", "--bucket", name)))
    log("S3 | Bucket criado na região " + region)
    block = aws("s3api", "get-public-access-block", "--bucket", name)["PublicAccessBlockConfiguration"]
    if not all(block.get(k) is True for k in ("BlockPublicAcls", "IgnorePublicAcls",
                                                "BlockPublicPolicy", "RestrictPublicBuckets")):
        raise RuntimeError("Bloqueio público incompleto. Upload cancelado.")
    log("S3 | Bloqueio de acesso público verificado (4/4)")
    obj = ["--bucket", name, "--key", key]
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "config.json"
        source.write_bytes(b'{"env":"lab","port":8080}\n')
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        cleanup.append(("objeto", lambda: aws("s3api", "delete-object", *obj)))
        aws("s3api", "put-object", *obj, "--body", str(source), "--server-side-encryption", "AES256")
        meta = aws("s3api", "head-object", *obj)
        if meta.get("ServerSideEncryption") != "AES256":
            raise RuntimeError("Criptografia SSE-S3 não confirmada")
        log("S3 | backup/config.json | SSE-S3 (AES256) | " + str(meta["ContentLength"]) + " bytes")
        # Simular configuração local danificada antes de restaurar a cópia.
        source.write_bytes(b'{"env":"lab","port":0}\n')
        if hashlib.sha256(source.read_bytes()).hexdigest() == digest:
            raise RuntimeError("Falha ao simular corrupção local")
        log("S3 | Alteração local detectada pelo SHA-256")
        start = time.monotonic()
        source.unlink()  # somente o arquivo sintético no diretório temporário
        aws("s3api", "get-object", *obj, str(source))
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise RuntimeError("O arquivo recuperado difere do original")
        log(f"S3 | Download e verificação em {time.monotonic()-start:.2f} s")
        log("S3 | Restauração OK | SHA-256 idêntico | " + digest)


def ec2(action, *args):
    return aws("ec2", action, *args)


def remove_group(group):
    for attempt in range(16):
        try:
            return ec2("delete-security-group", "--group-id", group)
        except RuntimeError as exc:
            if "DependencyViolation" not in str(exc) or attempt == 15:
                raise
            time.sleep(5)


def terminate(iid):
    ec2("terminate-instances", "--instance-ids", iid)
    ec2("wait", "instance-terminated", "--instance-ids", iid)


def web(cleanup):
    # A única origem HTTP permitida é o IPv4 de saída atual do cliente.
    ip = ipaddress.IPv4Address(subprocess.check_output(
        ["curl", "-4fsS", "--max-time", "12", "https://checkip.amazonaws.com"],
        stderr=subprocess.DEVNULL, text=True).strip())
    if not ip.is_global:
        raise RuntimeError("IPv4 de saída inválido")
    subnets = ec2("describe-subnets", "--filters", "Name=default-for-az,Values=true",
                  "Name=state,Values=available")["Subnets"]
    sub = next((s for s in subnets if s["AvailableIpAddressCount"] > 0), None)
    if not sub:
        raise RuntimeError("Sem sub-rede padrão disponível. Confira a região.")
    images = ec2("describe-images", "--owners", "amazon", "--filters",
                 "Name=name,Values=al2023-ami-2023.*-kernel-*-x86_64",
                 "Name=state,Values=available", "Name=architecture,Values=x86_64",
                 "Name=root-device-type,Values=ebs")["Images"]
    ami = max(images, key=lambda i: i["CreationDate"])
    log("EC2 | AMI " + ami["Name"])
    group = ec2("create-security-group", "--group-name", TAG, "--description",
                "Temporary HTTP lab", "--vpc-id", sub["VpcId"])["GroupId"]
    cleanup.append(("security group", lambda: remove_group(group)))
    ec2("authorize-security-group-ingress", "--group-id", group, "--protocol", "tcp",
        "--port", "8080", "--cidr", str(ip) + "/32")
    log("EC2 | Entrada TCP 8080 limitada a um IPv4 /32 | sem SSH")
    script = (BASE / "ec2/iniciar.sh").read_text(encoding="utf-8").replace("LAB_ID", TAG)
    disk = [{"DeviceName": ami["RootDeviceName"],
             "Ebs": {"DeleteOnTermination": True, "VolumeType": "gp3", "VolumeSize": 8}}]
    result = ec2("run-instances", "--count", "1", "--image-id", ami["ImageId"],
                 "--instance-type", "t3.micro", "--subnet-id", sub["SubnetId"],
                 "--associate-public-ip-address", "--security-group-ids", group,
                 "--metadata-options", "HttpTokens=required", "--client-token", TAG,
                 "--instance-initiated-shutdown-behavior", "terminate",
                 "--tag-specifications", "ResourceType=instance,Tags=[{Key=Name,Value=" + TAG + "}]",
                 "--block-device-mappings", json.dumps(disk), "--user-data", script)
    iid = result["Instances"][0]["InstanceId"]
    cleanup.append(("instância", lambda: terminate(iid)))
    log("EC2 | t3.micro criada | aguardando inicialização")
    ec2("wait", "instance-running", "--instance-ids", iid)
    inst = ec2("describe-instances", "--instance-ids", iid)["Reservations"][0]["Instances"][0]
    addr = ipaddress.IPv4Address(inst["PublicIpAddress"])
    if not addr.is_global:
        raise RuntimeError("Instância sem endereço público válido")
    url = f"http://{addr}:8080/"
    print("Endereço temporário para conferir localmente:", url)
    for _ in range(30):
        r = subprocess.run(["curl", "-fsS", "--noproxy", "*", "--max-time", "4",
                            "--write-out", "\n%{http_code}", url], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.endswith("\n200") and f"<code>{TAG}</code>" in r.stdout:
            log("EC2 | HTTP 200 OK | marcador da execução confirmado externamente via curl")
            break
        time.sleep(4)
    else:
        raise RuntimeError("Sem resposta HTTP 200 com o marcador. Verifique rota, IP e cloud-init.")

    # Mesma origem e porta. Só o caminho muda. O servidor precisa responder nos dois casos.
    for path, expected in [("ausente.html", "404"), ("index.html", "200")]:
        t0 = time.monotonic()
        probe = subprocess.run(["curl", "-sS", "--noproxy", "*", "--max-time", "6",
                                "--write-out", "\\n%{http_code}", url + path],
                               capture_output=True, text=True)
        body, _, status = probe.stdout.rpartition("\n")
        if probe.returncode or status != expected or (expected == "200" and f"<code>{TAG}</code>" not in body):
            raise RuntimeError(f"Resposta inesperada em /{path}. Esperado HTTP {expected}.")
        elapsed = round((time.monotonic() - t0) * 1000)
        log(f"EC2 | GET /{path} | HTTP {status} | {elapsed} ms incluindo o processo curl")


def main():
    global region
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regiao", required=True)
    parser.add_argument("--pausa", action="store_true", help="Aguardar até 5 min antes da limpeza")
    parser.add_argument("--projeto", choices=["s3", "ec2", "ambos"], default="ambos")
    args = parser.parse_args()
    region = args.regiao
    if not re.fullmatch(r"[a-z]{2}-[a-z]+-\d", region):
        sys.exit("Região inválida")
    REPORT.write_text("", encoding="utf-8")
    log(datetime.datetime.now(datetime.timezone.utc).isoformat() + " | " + region + " | " + TAG)
    cleanup = []
    failed = False
    try:
        ident = aws("sts", "get-caller-identity")
        if ":assumed-role/" not in ident["Arn"]:
            raise RuntimeError("Use a sessão temporária de função do sandbox")
        print("Confira a conta LOCALMENTE:", ident["Account"], "| região:", region)
        if input("Se esta é a conta do sandbox da EdN, digite EDN para iniciar: ").strip() != "EDN":
            log("Cancelado antes da criação de recursos.")
            return 1
        for project, run in [("s3", backup), ("ec2", web)]:
            if args.projeto in ("ambos", project):
                try:
                    run(cleanup)
                except Exception as exc:
                    failed = True
                    log(project + " | FALHA | " + (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__))
        if args.pausa and cleanup:
            log("Pausa de até 5 minutos para inspeção no console. Enter inicia a limpeza.")
            select.select([sys.stdin], [], [], 300)
    except (KeyboardInterrupt, Exception) as exc:
        failed = True
        log("Interrompido | " + (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__))
    finally:
        for name, action in reversed(cleanup):
            try:
                action()
                log("Limpeza OK | " + name)
            except Exception as exc:
                failed = True
                log("LIMPEZA PENDENTE | " + name + " | " +
                    (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__))
    if failed:
        log("Revise no console os recursos com nome " + TAG)
    else:
        log("Concluído. Todos os testes solicitados e a limpeza retornaram sucesso.")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
