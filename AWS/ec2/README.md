# 01 • Publicação e diagnóstico de um serviço HTTP no Amazon EC2

[Voltar aos laboratórios](../) · [Automação AWS CLI](../labs.py) · [User data em Bash](iniciar.sh)

**Cenário.** A instância Linux está em execução, mas isso basta para saber que a aplicação funciona? O teste verifica a página pela rede e procura um identificador específico daquela implantação.

## Evidências

Em 14/12/2026 foram executados dois testes no sandbox. Os recortes são da primeira execução. [Ver medições da segunda](../execucao.md).

**1. Infraestrutura.** A t3.micro em us-west-2c passou nas três verificações de status. O teste HTTP a seguir verificou a aplicação.

![Estado da instância e verificações](ec2-instancia.jpg)

**2. Diagnóstico.** A URL `/ausente.html` retornou 404. Houve resposta HTTP, então o caminho até o servidor funcionou.

![Resposta de arquivo inexistente](ec2-404.jpg)

**3. Correção.** Na mesma porta, `/index.html` retornou 200. A página continha o identificador gerado para o teste. Nenhuma regra de rede precisou mudar.

![Página servida pela EC2](ec2-pagina.jpg)

## Arquitetura

O cliente WSL faz uma requisição HTTP para a porta TCP 8080 do IPv4 público da instância. O Security Group aceita apenas a origem atual do cliente em /32. Não há acesso SSH. A instância usa Amazon Linux 2023, IMDSv2 obrigatório e um volume raiz gp3 de 8 GiB com exclusão no encerramento.

No primeiro boot, o cloud-init executa [iniciar.sh](iniciar.sh). O script grava uma página em `/srv/lab`, inicia o servidor HTTP do Python como usuário sem privilégios pelo systemd e testa o acesso local. A página contém só dados de demonstração. Este servidor simples é para laboratório.

## Pelo terminal

Execute da raiz do repositório no sandbox autorizado.

```bash
python3 AWS/labs.py --regiao us-west-2 --projeto ec2 --pausa
```

| Operação | Decisão |
| --- | --- |
| `describe-subnets` e `describe-images` | Selecionar sub-rede padrão disponível e AMI Amazon Linux 2023 x86_64 da Amazon |
| `create-security-group` e `authorize-security-group-ingress` | Criar grupo exclusivo e liberar somente TCP 8080 da origem /32 |
| `run-instances` | Criar uma t3.micro e fornecer os dados de inicialização |
| `wait instance-running` | Esperar o estado da máquina, ainda sem pressupor que a aplicação iniciou |
| `curl` | Exigir status 200 e o identificador correto na resposta |
| `terminate-instances`, `wait instance-terminated` e `delete-security-group` | Encerrar a máquina e liberar o grupo após a remoção da interface |

## Pelo console

Na pausa, abra **EC2 → Instâncias**, procure a tag Name exibida pelo programa e confira estado, tipo e segurança. Em **Armazenamento**, verifique o volume raiz. O endereço de teste é exibido só no terminal.

Para reproduzir manualmente em outra sessão:

1. Em **Executar instâncias**, escolha um nome novo, Amazon Linux 2023 x86_64 e t3.micro. Prossiga sem par de chaves, pois o exercício dispensa login remoto.
2. Use uma sub-rede pública do sandbox com rota para Internet Gateway e IPv4 público automático. Crie um novo grupo, remova a regra SSH e permita TCP personalizado 8080 apenas de **Meu IP** em /32.
3. Escolha 8 GiB gp3 com exclusão no encerramento. Em detalhes avançados, exija IMDSv2 e escolha **Encerrar** para o comportamento de desligamento.
4. Cole o conteúdo de [iniciar.sh](iniciar.sh) em dados do usuário, trocando as duas ocorrências de `LAB_ID` por um mesmo identificador de teste. O script agenda o desligamento em 12 minutos.
5. Quando a máquina iniciar, substitua o endereço abaixo e confira o status e o identificador no corpo.

```bash
curl -i --max-time 5 http://IP_PUBLICO:8080/
```

6. Encerre a instância, confira a remoção do volume raiz e exclua o grupo dedicado. Não remova a VPC nem a sub-rede compartilhada.

## Incidente simulado • link incorreto

Após confirmar que a página inicial está pronta, o programa faz duas novas requisições ao mesmo servidor.

| Caminho | Esperado | Interpretação |
| --- | --- | --- |
| `/ausente.html` | HTTP 404 | O servidor respondeu. O arquivo solicitado não existe. |
| `/index.html` | HTTP 200 e marcador correto | Corrigir o caminho resolveu o problema sem alterar a rede. |

Se o usuário recebeu 404, a primeira ação é conferir a URL e o conteúdo publicado. Abrir novas portas não corrige o caminho. O tempo de cada chamada inclui o início do processo curl e a transferência da resposta. Duas amostras não são um benchmark entre regiões.

## Como investigar falhas

- **Timeout:** confira o IPv4 de saída atual, a origem /32, a porta e a rota da sub-rede. Uma VPN pode mudar o IP.
- **Conexão recusada:** verifique se o serviço terminou de iniciar. Consulte o log do sistema da instância para procurar a mensagem de teste local.
- **HTTP 200 com página diferente:** confira o destino e o identificador. Uma resposta bem-sucedida pode vir de outra aplicação.

[Dados do usuário no EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/user-data.html) · [Regras de grupos de segurança](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)
