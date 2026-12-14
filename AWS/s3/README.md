# 02 • Recuperação de um backup privado no Amazon S3

[Voltar aos laboratórios](../) · [Código da função backup](../labs.py)

**Cenário.** Um arquivo de configuração desapareceu do diretório local. Para restaurar o serviço, é preciso recuperar a cópia do bucket e comprovar que os bytes são os mesmos.

## Evidências

Em 14/12/2026, a recuperação produziu o mesmo SHA-256 nas duas execuções. O tempo medido foi de 1,07 s na primeira e 1,01 s na segunda. [Ver registro e hash](../execucao.md).

**1.** Arquivo de 26 bytes sob o prefixo `backup/` no bucket temporário.

![Objeto config.json no S3](s3-objeto.jpg)

**2.** As quatro opções de bloqueio público estavam ativas. Elas restringem acesso público por ACLs e políticas.

![Quatro bloqueios ativos](s3-bloqueio.jpg)

**3.** A propriedade do objeto confirma criptografia em repouso com chaves gerenciadas pelo S3. A integridade foi verificada separadamente pela comparação dos hashes.

![Criptografia do objeto](s3-criptografia.jpg)

## Fluxo

1. Criar um bucket temporário e verificar as quatro opções de bloqueio de acesso público.
2. Gerar um JSON de teste e calcular o SHA-256 antes do envio.
3. Enviar o arquivo para a chave `backup/config.json` com criptografia SSE-S3. Consultar os metadados para confirmar o algoritmo e o tamanho.
4. Simular uma alteração local na porta de 8080 para 0. Detectar a divergência de SHA-256, remover apenas o arquivo sintético e restaurar o original. Medir o tempo até a validação.
5. Remover o objeto e depois o bucket. O código não esvazia buckets existentes.

## Pelo terminal

Na raiz do repositório, com a conta educacional configurada, execute:

```bash
python3 AWS/labs.py --regiao us-west-2 --projeto s3 --pausa
```

| AWS CLI | O que observar |
| --- | --- |
| `s3api create-bucket` | Nome exclusivo e região |
| `s3api get-public-access-block` | Todos os quatro campos verdadeiros |
| `s3api put-object` e `head-object` | Chave, tamanho e criptografia AES256 |
| `s3api get-object` | Arquivo restaurado e SHA-256 igual ao original |
| `s3api delete-object` e `delete-bucket` | Remoção em ordem de dependência |

## Pelo console

Para conferir o mesmo teste, abra **S3 → Buckets de uso geral** e procure o nome exibido pelo script durante a pausa. Em **Permissões**, confira o bloqueio de acesso público. Em **Objetos → backup/ → config.json → Propriedades**, confira o tamanho e a criptografia.

Para refazer manualmente em outra sessão:

1. Crie um bucket de uso geral com nome único, ACLs desativadas, bloqueio público integral, SSE-S3 e versionamento desativado neste exercício.
2. Crie uma pasta chamada `backup`. Em um diretório vazio do WSL, gere o arquivo de teste e registre o hash.

```bash
printf '%s\n' '{"env":"lab","port":8080}' > config.json
sha256sum config.json
```

3. Carregue o arquivo na pasta. Baixe o objeto para outro diretório e compare o SHA-256 do download com o valor inicial. Preserve o original até concluir a comparação.
4. Exclua o objeto e a pasta de teste antes de remover o bucket criado por você.

## O que o teste comprova

O hash de referência é calculado antes da alteração. Uma divergência acusa mudança nos bytes, sem explicar a causa. Após a restauração, o script exige igualdade com o hash original. O tempo registrado cobre a remoção local, a chamada à CLI, o download e a validação. Não representa o tempo de recuperação de uma aplicação inteira.

## Diagnóstico

**A cópia foi baixada, mas o hash mudou.** Verifique a chave, o conteúdo e as quebras de linha. O texto pode parecer igual e ter bytes diferentes. Não use o ETag como substituto universal do SHA-256.

**AccessDenied.** Verifique se a sessão temporária ainda vale e se o papel permite a operação indicada. Não é necessário tornar o bucket público para restaurar o objeto.

**Limite do teste.** Esta cópia protege contra perda local. Se o próprio objeto for sobrescrito, sem versionamento o procedimento não recupera a versão anterior.

[Documentação sobre bloqueio público](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html) · [Criptografia SSE-S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingServerSideEncryption.html)
