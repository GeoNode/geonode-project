# GeoNode Project 5.1.x em português brasileiro

Distribuição do GeoNode Project mantida pela IDE LAGEAMB, com GeoNode e GeoNode MapStore Client fixados em 5.1.1. A branch de distribuição é `5.1.x-pt-br`. [Fork no GitHub](https://github.com/edsonflavio/geonode-project) · [GeoNode Project oficial](https://github.com/GeoNode/geonode-project)

## Iniciar uma instalação

Instale Git, Python 3, Docker Engine e o plugin Docker Compose v2. Quando a branch estiver disponível no fork, faça o clone com `git clone --branch 5.1.x-pt-br --single-branch https://github.com/edsonflavio/geonode-project.git`. Em uma máquina com as portas 80, 443, 5432, 8000 e 8080 disponíveis, execute na raiz do projeto:

```bash
python3 create-envfile.py --project-name minha_ide --hostname localhost --noinput
docker compose up -d --build
docker compose ps
```

Abra `http://localhost/` depois que o Django estiver saudável. Use a credencial de administrador gerada no seu `.env`. Guarde esse arquivo em local seguro. O gerador sobrescreve o `.env` existente quando executado com `--noinput`.

Para um domínio público com HTTPS, configure o DNS e gere o ambiente inicial com `python3 create-envfile.py --project-name minha_ide --hostname seu.dominio --https --email seu-email --noinput`. Confira o `.env` e inicie com `docker compose --profile https up -d --build`, que habilita o serviço de certificados.

## Nome da instalação

O gerador grava `PROJECT_NAME` no `.env`. Use até 58 caracteres, com uma letra minúscula inicial seguida de letras minúsculas, dígitos ou sublinhados. O Compose usa esse valor no nome do projeto e nos prefixos de imagens, contêineres e volumes. Em ambientes novos, os nomes padrão dos bancos e dos usuários PostgreSQL também derivam dele. O pacote Python `geonode_project` é o mesmo para todas as instalações.

Para atualizar uma instalação existente, faça uma cópia do `.env`. Renomeie a chave `COMPOSE_PROJECT_NAME` para `PROJECT_NAME` mantendo o valor original. Aponte `DJANGO_SETTINGS_MODULE` para `geonode_project.settings`. Preserve as configurações dos bancos e as credenciais. Usar outro nome seleciona outros volumes.

## Tradução e operação

- [Tradução PT-BR](TRADUCAO-PT_BR.md) descreve os catálogos, a autoria e os procedimentos de compilação, publicação e auditoria.
- O diagnóstico do GeoServer documenta os timeouts de conexões PostGIS e o resultado do teste de restauração. [Diagnóstico do GeoServer](GeoServer_Diagnostico.md)
- Para parar a instalação, execute `docker compose stop`. Os volumes do Compose persistem os dados entre inicializações.
- Para gerar um backup em `/backup_restore`, execute `docker compose exec django sh geonode_project/br/backup.sh`. O script de restauração no mesmo diretório recebe `SOURCE_URL` e `TARGET_URL` via ambiente e usa o arquivo mais recente desse volume.
