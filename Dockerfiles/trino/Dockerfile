# Trino with Hudi's own Trino connector (hudi-trino) in place of Trino's built-in Hudi plugin.
# hudi-trino 1.2.1 can read the Hudi 1.x archived timeline (apache/hudi #13994, PR #19732); the built-in
# plugin fails with "TrinoHudiFileReaderFactory does not support Parquet file reader".
ARG TRINO_VERSION=483

FROM maven:3.9-eclipse-temurin-21 AS plugin
WORKDIR /build
COPY pom.xml .
RUN mvn -B -q package \
 && test -n "$(ls target/hudi-plugin/hudi-trino-*.jar)"

FROM trinodb/trino:${TRINO_VERSION}
USER root
RUN rm -rf /usr/lib/trino/plugin/hudi
COPY --from=plugin --chown=trino:trino /build/target/hudi-plugin/ /usr/lib/trino/plugin/hudi/
USER trino
