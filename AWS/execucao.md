# Registro de validação • 14/12/2026

[Amazon S3](s3/) · [Amazon EC2](ec2/) · [Como reproduzir](README.md)

Segunda execução, iniciada às 15h00 de Brasília em us-west-2. Trechos do relatório gerado pelo script no WSL. Foram omitidos o identificador da execução e o aviso de pausa. A remoção registrada abaixo se refere aos recursos desta execução.

```text
S3 | Bucket criado na região us-west-2
S3 | Bloqueio de acesso público verificado (4/4)
S3 | backup/config.json | SSE-S3 (AES256) | 26 bytes
S3 | Alteração local detectada pelo SHA-256
S3 | Download e verificação em 1.01 s
S3 | Restauração OK | SHA-256 idêntico | afc27e4d118d2afcdf9e56fa89aca3f8faaf20210c4e353b690d98dca495eba7
EC2 | AMI al2023-ami-2023.12.20261211.0-kernel-6.12-x86_64
EC2 | Entrada TCP 8080 limitada a um IPv4 /32 | sem SSH
EC2 | t3.micro criada | aguardando inicialização
EC2 | HTTP 200 OK | marcador da execução confirmado externamente via curl
EC2 | GET /ausente.html | HTTP 404 | 408 ms incluindo o processo curl
EC2 | GET /index.html | HTTP 200 | 407 ms incluindo o processo curl
Limpeza OK | instância
Limpeza OK | security group
Limpeza OK | objeto
Limpeza OK | bucket
Concluído. Todos os testes solicitados e a limpeza retornaram sucesso.
```

O arquivo de teste é gerado localmente. Para reproduzir a verificação do valor original, use:

```bash
printf '%s\n' '{"env":"lab","port":8080}' | sha256sum
```

A diferença de tempo entre as duas execuções não demonstra ganho de desempenho. A comparação relevante é entre os bytes antes e depois da recuperação e entre as respostas dos dois caminhos HTTP.
