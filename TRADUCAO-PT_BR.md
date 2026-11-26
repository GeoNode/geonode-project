# Tradução PT-BR do GeoNode 5.1.x

Responsável pela revisão brasileira — **Edson Flavio de Souza** (`edson.flavio@ufpr.br/edson.flavio@gmail.com`). Os catálogos gettext registram o responsável em `Last-Translator` e a data em `PO-Revision-Date`, mantendo os créditos anteriores, a equipe e o identificador do projeto GeoNode.

## Instalação

Siga a [instalação do projeto](README.md). O ambiente gerado de `.env.sample` já habilita português brasileiro. O Dockerfile instala os catálogos no ambiente Python, mescla o fragmento do cabeçalho e aplica a correção de propriedades ao bundle do MapStore Client 5.1.0. O Django executa `collectstatic` na inicialização e o Nginx publica o volume de estáticos.

| Camada | Código | Uso |
| --- | --- | --- |
| GeoNode interno | `pt` | `LANGUAGE_CODE`, indexação e valor no perfil |
| Django e seletor de idioma | `pt-br` | `LANGUAGES` e a rota `/pt-br/admin/` |
| gettext | `pt_BR` | Diretório de locale |
| MapStore | `pt-BR` | Catálogos JSON de interface |

Use `LANGUAGE_CODE=pt` no `.env` e mantenha `pt-br` na lista `LANGUAGES`. O GeoNode usa códigos de duas letras na indexação e no perfil. `PROFILE_LANGUAGE_CHOICES` deriva da lista de idiomas para preservar essa convenção também após o login.

## Editar e publicar

- `src/geonode_project/locale/pt_BR/LC_MESSAGES/` contém os catálogos gettext prioritários da aplicação. Use `django.po` para páginas renderizadas pelo servidor e `djangojs.po` para o JavaScript legado.
- `addons/geonode_pt_br/django/geonode/locale/pt_BR/LC_MESSAGES/` contém os catálogos instalados no pacote GeoNode. Traduções do cabeçalho e dos títulos renderizados pelo Django também estão no fragmento `addons/geonode_pt_br/patches/navbar-django.pt-BR.po`.
- `addons/geonode_pt_br/mapstore/static/mapstore/{gn-translations,ms-translations}/data.pt-BR.json` contém as traduções usadas pelo cliente. A chave `messages.resourcesCatalog.geostoriesFilter` no catálogo `ms-translations` define o rótulo **Mapas Narrativos** em **Todos os Recursos**. Mantenha consistentes as cópias de estáticos em `src/geonode_project/static/mapstore/`.

Preserve identificadores, placeholders, plurais, expressões ICU, URLs e HTML ao editar. Instale GNU gettext na máquina de desenvolvimento para recompilar os arquivos `.mo`.

```bash
python3 scripts/translate_pt_br.py --check-only
python3 scripts/translate_pt_br.py --compile
docker compose build django
docker compose up -d --no-build --wait django celery
```

Ao publicar a correção do painel de propriedades, o build inclui uma revisão nas URLs dos scripts do MapStore. O navegador busca o bundle corrigido mesmo com a versão anterior armazenada em cache. Os textos padrão de resumo e informações suplementares são traduzidos na exibição. Os metadados gravados no dataset são preservados.

O wrapper `scripts/translate_pt_br.sh` aceita os mesmos argumentos. Use `--update-env` para alinhar o idioma de um ambiente existente. `--source /caminho/LC_MESSAGES` importa explicitamente os quatro arquivos gettext de outro diretório para o catálogo da aplicação. `--compile` recompila os catálogos locais e do adicional no lugar.

## Instalar em outro projeto GeoNode 5.1.x

Para uma instalação Python com GeoNode e GeoNode MapStore Client 5.1.0, ative o ambiente do projeto de destino e informe o diretório que contém os dois pacotes:

```bash
OVERLAY=addons/geonode_pt_br
SITE_PACKAGES="$(python -c 'import geonode; from pathlib import Path; print(Path(geonode.__file__).resolve().parent.parent)')"
python3 "$OVERLAY/tools/install_overlay.py" "$SITE_PACKAGES" --dry-run
python3 "$OVERLAY/tools/install_overlay.py" "$SITE_PACKAGES"
python3 "$OVERLAY/patches/merge_navbar_django_catalog.py" "$SITE_PACKAGES/geonode/locale/pt_BR/LC_MESSAGES"
python3 "$OVERLAY/patches/patch_resource_details_bundle.py" "$SITE_PACKAGES/geonode_mapstore_client"
```

No projeto de destino, aplique as convenções de idioma acima, execute `python manage.py collectstatic --noinput` e reinicie os processos web. O patch de propriedades valida as assinaturas do bundle distribuído no wheel 5.1.0. Para outra revisão da série, confira as assinaturas antes de publicar.

## Validar e auditar

Em execução, confira `/pt-br/admin/`, o menu e o filtro de **Todos os Recursos**. Abra as propriedades de um conjunto de dados sem resumo e confira os campos padrão e os controles de prévia. Consulte o JSON em `/static/mapstore/ms-translations/data.pt-BR.json` para confirmar o conteúdo publicado pelo Nginx. Se o idioma estiver correto antes do login e diferente depois, confira se o perfil salva `pt` e se esse código está em `PROFILE_LANGUAGE_CHOICES`.

Para comparar as traduções com os arquivos ingleses do wheel correspondente, aponte `UPSTREAM` para o diretório `geonode_mapstore_client/static/mapstore` de uma instalação com a mesma versão:

```bash
OVERLAY=addons/geonode_pt_br
LOCALE="$OVERLAY/django/geonode/locale/pt_BR/LC_MESSAGES"
MAPSTORE="$OVERLAY/mapstore/static/mapstore"
python3 "$OVERLAY/tools/validate_overlay.py" \
  "$UPSTREAM/gn-translations/data.en-US.json" "$MAPSTORE/gn-translations/data.pt-BR.json"
python3 "$OVERLAY/tools/audit_i18n.py" \
  --django-po "$LOCALE/django.po" --djangojs-po "$LOCALE/djangojs.po" \
  --gn-en "$UPSTREAM/gn-translations/data.en-US.json" --gn-ptbr "$MAPSTORE/gn-translations/data.pt-BR.json" \
  --ms-en "$UPSTREAM/ms-translations/data.en-US.json" --ms-ptbr "$MAPSTORE/ms-translations/data.pt-BR.json" \
  --output /tmp/geonode-i18n-audit.json
```

O relatório lista lacunas, entradas iguais ao inglês e chaves obsoletas. Contra os catálogos do wheel 5.1.0, a auditoria encontrou 142 chaves ausentes no catálogo do cliente GeoNode e 230 no catálogo do MapStore, com zero divergências de placeholders nas chaves compartilhadas. O validador retorna erro enquanto houver lacunas.

`draft_translate_deepl.py --help` descreve a geração opcional de rascunhos para revisão humana, com `DEEPL_API_KEY` no ambiente.
