#!/bin/sh
set -eu

nginx_template=/etc/nginx/nginx.conf.envsubst
geonode_template=/etc/nginx/sites-enabled/geonode.conf.envsubst
map_marker='map $http_accept_language $geoserver_accept_language {'
header_marker='proxy_set_header Accept-Language $geoserver_accept_language;'

# /etc/nginx is a named volume, so apply the overrides after it is mounted.
if [ ! -f "$nginx_template" ] || [ ! -f "$geonode_template" ]; then
    echo "Expected Nginx templates were not found" >&2
    exit 1
fi

if ! grep -Fq "$map_marker" "$nginx_template"; then
    if ! grep -Fq 'http {' "$nginx_template"; then
        echo "Could not find the Nginx http block" >&2
        exit 1
    fi

    sed -i '/^[[:space:]]*http {[[:space:]]*$/a\
    map $http_accept_language $geoserver_accept_language {\
        default $http_accept_language;\
        ~^([^,]+,[[:space:]]*[^,]+,[[:space:]]*[^,]+),[[:space:]]*[^,]+,[[:space:]]*[^,]+,[[:space:]]*[^,]+ $1;\
    }' "$nginx_template"
fi

if ! grep -Fq "$header_marker" "$geonode_template"; then
    if ! grep -Fq 'location /geoserver {' "$geonode_template" ||
        ! grep -Fq 'proxy_pass http://$upstream;' "$geonode_template"; then
        echo "Could not find the GeoServer proxy location" >&2
        exit 1
    fi

    sed -i '/^location \/geoserver {/,/^}/{
        /proxy_pass http:\/\/\$upstream;/a\
  proxy_set_header Accept-Language $geoserver_accept_language;
    }' "$geonode_template"
fi

exec /docker-entrypoint.sh "$@"
