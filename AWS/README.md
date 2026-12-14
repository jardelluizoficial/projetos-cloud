# AWS • Operações em sandbox

[Início](../) · [01 • EC2](ec2/) · [02 • S3](s3/)

O script [labs.py](labs.py) chama a AWS CLI pelo Python, sem bibliotecas externas. O [user data](ec2/iniciar.sh) da instância é Bash. Para estudar cada serviço separadamente, use `--projeto s3` ou `--projeto ec2`. As instruções manuais ficam nas páginas dos projetos.

## Como reproduzir

Use Linux ou WSL com Python 3.9+, curl e AWS CLI v2. Entre no sandbox da Escola da Nuvem e configure a sessão temporária no seu ambiente. Confira a região autorizada e se há tempo para a limpeza. No exemplo, a região é Oregon. Execute da raiz do repositório.

```bash
python3 AWS/test_labs.py -v
python3 AWS/labs.py --regiao us-west-2 --pausa
```

1. Confira localmente o número da conta que o STS retornou. Digite `EDN` só se for o sandbox. O script exige uma sessão de função temporária.
2. Acompanhe a cópia e a recuperação no S3, depois a inicialização no EC2. O cliente usa o serviço checkip da AWS para limitar a entrada ao IPv4 de saída atual.
3. Durante a pausa de até cinco minutos, procure o nome `edn-lab-…` no console. Não altere os recursos durante a execução. Pressione Enter para adiantar a limpeza.
4. Confira as mensagens finais e revise o console. O resumo local em `AWS/resultado-local.txt` é substituído a cada execução e fica fora do Git.

## Custos e limites

A execução pode consumir créditos de EC2, volume EBS gp3 de 8 GiB, IPv4 público, requisições e armazenamento S3. O custo varia com região e tempo ativo. A pausa é opcional. Evite executar os dois modos ao mesmo tempo.

Se o ambiente expirar ou o processo for encerrado à força, confira o nome registrado no início. Termine somente a instância do teste, verifique o volume raiz e então exclua o grupo de segurança criado para ela. Apague o objeto de teste e o bucket vazio. Não apague outros recursos da conta. O desligamento agendado no Linux depende de o user data iniciar e não remove o grupo nem o bucket.

## O que os testes locais verificam

Os cinco testes simulam respostas da AWS e do curl. Cobrem o fluxo normal, bloqueio público incompleto, restauração corrompida, recusa de criação do EC2 e página incorreta com status 200. Não consomem créditos e não comprovam implantação na nuvem.

## Próxima etapa

Reproduzir a infraestrutura em Terraform após comparar a criação manual e a execução via CLI. Para o S3, estender o backup com versionamento e política de ciclo de vida.
