# Trino with Hudi's own Trino connector (hudi-trino) in place of Trino's built-in Hudi plugin.
# hudi-trino 1.2.1 can read the Hudi 1.x archived timeline (apache/hudi #13994, PR #19732); the built-in
# plugin fails with "TrinoHudiFileReaderFactory does not support Parquet file reader".
# The plugin directory is assembled with Hudi's Trino plugin shim (pom.xml + HudiPlugin.java, copied from
# apache/hudi release-1.2.1 docker/trino/shim), which bundles Trino's dependency versions.
ARG TRINO_VERSION=483

FROM maven:3.9-eclipse-temurin-25 AS plugin
ARG TRINO_VERSION
WORKDIR /build
COPY pom.xml .
COPY src ./src
RUN mvn -B -q clean package -DskipTests -Dmaven.gitcommitid.skip=true \
 && test -d target/trino-hudi-${TRINO_VERSION} \
 && cp -r target/trino-hudi-${TRINO_VERSION} /hudi-plugin

FROM public.ecr.aws/docker/library/eclipse-temurin:25.0.5.1_2-jdk AS jdk

FROM trinodb/trino:${TRINO_VERSION}
USER root
# Trino 483 ships JDK 25.0.3; patched Temurin 25.0.5.1 replaces it (CVE-2026-114938, Java4Shell).
RUN rm -rf /usr/lib/jvm/jdk-25.0.3+9 /usr/lib/trino/plugin/hudi
COPY --from=jdk /opt/java/openjdk /usr/lib/jvm/temurin/jdk-25
ENV JAVA_HOME=/usr/lib/jvm/temurin/jdk-25 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/jvm/temurin/jdk-25/bin
COPY --from=plugin --chown=trino:trino /hudi-plugin/ /usr/lib/trino/plugin/hudi/
USER trino
