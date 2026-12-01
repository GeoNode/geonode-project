# Diagnóstico do GeoServer

## Sintoma

O login era aceito, mas as camadas e os dados do GeoServer não eram lidos.

## Evidências coletadas

Na primeira reconstrução, com `GEONODE_BASE_IMAGE_VERSION=5.1.0` e GeoServer
`2.27.3-latest`, o container não conseguia iniciar o contexto `/geoserver`.
O log registrava `BeanCurrentlyInCreationException` para o bean
`authenticationManager`; a falha ocorria antes de uma leitura normal de dados
OGC, não sendo apenas uma falha de senha.

O projeto foi alinhado para a matriz do GeoNode 5.1.0: GeoNode `5.1.0`,
GeoServer `2.28.5-latest` e GeoServer data `2.28.5-latest`.

Depois da reconstrução, as verificações foram:

- GeoServer `healthy`;
- REST sem autenticação: `401`;
- REST autenticado (`/rest/about/version`): `200`;
- catálogo WFS interno e pelo HTTPS público: `200`;
- listagem REST autenticada: `200`, com as camadas existentes;
- traduções MapStore GeoNode e MapStore core: `200`.

## Procedimento de recuperação

1. Confirmar que GeoNode e GeoServer pertencem à mesma matriz.
2. Atualizar as variáveis `GEOSERVER_BASE_IMAGE_VERSION` e
   `GEOSERVER_DATA_BASE_IMAGE_VERSION` no `.env` local.
3. Reconstruir:

   ```bash
   docker compose build geoserver data-dir-conf
   docker compose up -d
   ```

4. Confirmar `docker compose ps` e testar REST/OWS com timeout.
5. Se o REST retornar `401` sem credenciais e `200` com credenciais, a
   autenticação está funcionando; investigar então permissões, workspace,
   datastore ou o pedido OGC específico.

## Timeout dos datastores PostGIS

Para evitar que o **Layer Preview** fique bloqueado enquanto uma camada tenta
acessar um PostgreSQL externo, edite o datastore em:

`GeoServer → Data → Stores → <datastore> → Edit`

Recomenda-se iniciar com:

- `Connection timeout`: `5` segundos;
- `Min connections`: `0`;
- `Max connections`: `5`;
- `Validate connections`: habilitado;
- `Test while idle`: habilitado;
- `Max connection idle time`: `300` segundos.

O `Connection timeout` controla a espera do pool por uma conexão. Para
datastores externos, configure também os parâmetros JDBC do PostgreSQL, quando
disponíveis no formulário do datastore:

```text
connectTimeout=5
socketTimeout=30
```

`connectTimeout` limita a abertura da conexão e `socketTimeout` limita a espera
por dados depois que a conexão foi aberta. Salve a configuração, recarregue o
GeoServer e teste o preview. O timeout reduz o impacto de uma camada
indisponível, mas não substitui a correção da conectividade, credenciais e
permissões do PostgreSQL externo.

Não altere senhas diretamente nos arquivos XML do volume
`${PROJECT_NAME}-gsdatadir`; use a interface administrativa ou a API REST, com
backup do volume antes da alteração.

Os ajustes do teste de timeout foram aplicados ao `.env` de avaliação local.

## Restauração de backup

No teste isolado com GeoServer 2.28.5, o backup foi gerado e o checksum foi
validado. A restauração chegou à etapa 11 de 11 e permaneceu em `STARTED` até
o limite do teste. O log do GeoServer mostrou uma `NullPointerException` ao
carregar a configuração WPS durante `FinalizeRestoreTasklet`, nas chamadas
`onReset` e `onReload`. A restauração completa segue pendente de validação.
