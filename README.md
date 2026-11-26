# IDE LAGEAMB · GeoNode 5.1.x

Distribuição do GeoNode Project para a IDE LAGEAMB, com GeoNode e GeoNode MapStore Client fixados em 5.1.0. A branch de distribuição é `5.1.x-pt-br`. [Fork no GitHub](https://github.com/edsonflavio/geonode-project) · [GeoNode Project oficial](https://github.com/GeoNode/geonode-project)

## Iniciar uma instalação

Instale Git, Python 3, Docker Engine e o plugin Docker Compose v2. Quando a branch estiver disponível no fork, faça o clone com `git clone --branch 5.1.x-pt-br --single-branch https://github.com/edsonflavio/geonode-project.git ide_lageamb`. Em uma máquina com as portas 80, 443, 5432, 8000 e 8080 disponíveis, execute na raiz do projeto:

```bash
python3 create-envfile.py --hostname localhost --noinput
docker compose up -d --build
docker compose ps
```

Abra `http://localhost/` depois que o Django estiver saudável. Use a credencial de administrador gerada no seu `.env`. Guarde esse arquivo em local seguro. O gerador sobrescreve o `.env` existente quando executado com `--noinput`.

Para um domínio público com HTTPS, configure o DNS e gere o ambiente inicial com `python3 create-envfile.py --hostname seu.dominio --https --email seu-email --noinput`. Faça os ajustes específicos da instalação no `.env` antes de iniciar o Compose.

## Tradução e operação

- [Tradução PT-BR](TRADUCAO-PT_BR.md) descreve os catálogos, a autoria e os procedimentos de compilação, publicação e auditoria.
- [Diagnóstico do GeoServer](GeoServer_Diagnostico.md) documenta os timeouts de conexões PostGIS.
- Para parar a instalação, execute `docker compose stop`. Os volumes do Compose persistem os dados entre inicializações.
- Os scripts de backup e restauração estão em `src/ide_lageamb/br/` e são executados no contêiner Django.
