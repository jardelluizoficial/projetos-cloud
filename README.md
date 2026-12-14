# Projetos Cloud

Laboratórios de operações em nuvem. Cada roteiro parte de uma falha ou necessidade, propõe um teste reproduzível e termina com a retirada dos recursos temporários.

| Projeto | Pergunta operacional | Critério de sucesso |
| --- | --- | --- |
| [Backup privado no Amazon S3](AWS/s3/) | Se eu perder o arquivo local, consigo recuperá-lo intacto? | SHA-256 igual ao original e acesso público bloqueado |
| [Servidor Linux no Amazon EC2](AWS/ec2/) | A aplicação está respondendo de fora da instância? | HTTP 200 e identificador exclusivo da implantação |

## Resultados de 14/12/2026

Duas execuções no sandbox do AWS re/Start, em Oregon (us-west-2). O provisionamento usou AWS CLI no WSL, com automação em Python e Bash. A conferência foi feita no console e no navegador. Os roteiros incluem os passos para repetir cada laboratório manualmente.

| Teste | Execução 1 | Execução 2 |
| --- | --- | --- |
| Recuperação de 26 bytes no S3 | SHA-256 idêntico em 1,07 s | SHA-256 idêntico em 1,01 s |
| GET /ausente.html | 404 em 413 ms | 404 em 408 ms |
| GET /index.html | 200 em 415 ms | 200 em 407 ms |

Os tempos são observações individuais do cliente, incluindo a inicialização do comando. O 404 foi provocado de propósito para testar a diferença entre uma URL incorreta e um servidor indisponível.

[Prints do S3](AWS/s3/#evidências) · [Prints da EC2](AWS/ec2/#evidências) · [Registro da segunda execução](AWS/execucao.md)

[Executar os laboratórios](AWS/) · [Script de automação](AWS/labs.py) · [Laboratórios de sistemas operacionais](https://github.com/jardelluizoficial/sistemas-operacionais)

Os roteiros usam dados fictícios e credenciais temporárias da sessão local. Não há chaves, arquivos de perfil nem tokens no código.
