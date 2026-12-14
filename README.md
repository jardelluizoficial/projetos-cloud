# Projetos Cloud

Laboratórios de operações em nuvem. Cada roteiro parte de uma falha ou necessidade, propõe um teste reproduzível e termina com a retirada dos recursos temporários.

| Projeto | Pergunta operacional | Critério de sucesso |
| --- | --- | --- |
| [Backup privado no Amazon S3](AWS/s3/) | Se eu perder o arquivo local, consigo recuperá-lo intacto? | SHA-256 igual ao original e acesso público bloqueado |
| [Servidor Linux no Amazon EC2](AWS/ec2/) | A aplicação está respondendo de fora da instância? | HTTP 200 e identificador exclusivo da implantação |

[Executar os laboratórios](AWS/) · [Script de automação](AWS/labs.py) · [Laboratórios de sistemas operacionais](https://github.com/jardelluizoficial/sistemas-operacionais)

Os roteiros usam dados fictícios e credenciais temporárias da sessão local. Não há chaves, arquivos de perfil nem tokens no código.
