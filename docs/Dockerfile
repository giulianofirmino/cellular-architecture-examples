FROM node:20-alpine AS visualizadores
WORKDIR /v
RUN npm pack swagger-ui-dist@5.36.0 @asyncapi/react-component@2.6.5 --silent \
 && mkdir -p swagger asyncapi \
 && tar xzf swagger-ui-dist-*.tgz -C swagger --strip-components=1 \
 && tar xzf asyncapi-react-component-*.tgz -C asyncapi --strip-components=1

FROM nginx:1.27-alpine
COPY --from=visualizadores /v/swagger/swagger-ui-bundle.js /v/swagger/swagger-ui.css /srv/vendor/swagger/
COPY --from=visualizadores /v/asyncapi/browser/standalone/index.js /srv/vendor/asyncapi/standalone.js
COPY --from=visualizadores /v/asyncapi/styles/default.min.css /srv/vendor/asyncapi/default.min.css
COPY docs/nginx.conf /etc/nginx/conf.d/default.conf
COPY docs/ /srv/docs/
EXPOSE 8080
