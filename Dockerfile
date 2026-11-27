FROM geonode/geonode-base:latest-ubuntu-24.04@sha256:11d2602da6120dc764149ae74063755587960107fa407b0e1bbb77c8eac1767f
LABEL GeoNode development team

RUN mkdir -p /usr/src/geonode-project

RUN apt-get update -y && apt-get install curl wget unzip gnupg2 locales -y

RUN sed -i -e 's/# C.UTF-8 UTF-8/C.UTF-8 UTF-8/' /etc/locale.gen && \
    locale-gen
ENV LC_ALL C.UTF-8
ENV LANG C.UTF-8

COPY src /usr/src/geonode-project/
WORKDIR /usr/src/geonode-project

COPY src/wait-for-databases.sh /usr/bin/wait-for-databases
RUN chmod +x /usr/bin/wait-for-databases
RUN chmod +x /usr/src/geonode-project/tasks.py \
    && chmod +x /usr/src/geonode-project/entrypoint.sh

COPY src/celery.sh /usr/bin/celery-commands
RUN chmod +x /usr/bin/celery-commands

COPY src/celery-cmd /usr/bin/celery-cmd
RUN chmod +x /usr/bin/celery-cmd

RUN export CPUCOUNT=2 && \
    yes w | pip install --src /usr/src -r requirements.txt &&\
    yes w | pip install -e .

COPY addons/geonode_pt_br /opt/geonode_pt_br
RUN SITE_PACKAGES="$(python -c 'import site; print(site.getsitepackages()[0])')" && \
    python /opt/geonode_pt_br/tools/install_overlay.py "$SITE_PACKAGES" --series 5.1.x && \
    python /opt/geonode_pt_br/patches/merge_navbar_django_catalog.py \
        "$SITE_PACKAGES/geonode/locale/pt_BR/LC_MESSAGES" && \
    python /usr/src/geonode-project/patch_mapstore_511.py \
        "$SITE_PACKAGES/geonode_mapstore_client" /opt/geonode_pt_br/patches

RUN apt-get autoremove --purge &&\
    apt-get clean &&\
    rm -rf /var/lib/apt/lists/*

EXPOSE 8000
