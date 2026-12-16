FROM composer:2 AS composer_bin

FROM ubuntu:24.04

ARG OPEN_AUDIT_TAG=Open-AudIT_6.0.4
ENV DEBIAN_FRONTEND=noninteractive \
    COMPOSER_ALLOW_SUPERUSER=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    apache2 \
    apache2-utils \
    ca-certificates \
    cron \
    curl \
    gettext-base \
    git \
    libapache2-mod-php \
    libcrypt-cbc-perl \
    mariadb-client \
    nmap \
    openssl \
    php \
    php-bcmath \
    php-cli \
    php-curl \
    php-gd \
    php-intl \
    php-ldap \
    php-mbstring \
    php-mysql \
    php-snmp \
    php-xml \
    php-zip \
    smbclient \
    snmp \
    tzdata \
    unzip \
    && rm -rf /var/lib/apt/lists/*

COPY --from=composer_bin /usr/bin/composer /usr/bin/composer

# Open-AudIT 6.0.4 ソース取得とComposerパッケージ導入
RUN git clone --branch "${OPEN_AUDIT_TAG}" --depth 1 \
    https://github.com/Opmantek/open-audit.git /usr/local/open-audit \
    && cd /usr/local/open-audit \
    && composer install --no-dev --optimize-autoloader --no-interaction

# PHP推奨設定
RUN PHP_VER=$(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;') \
    && printf "memory_limit = 512M\nmax_execution_time = 300\nupload_max_filesize = 50M\npost_max_size = 50M\n" \
       > "/etc/php/${PHP_VER}/apache2/conf.d/99-openaudit.ini"

# Apacheモジュール有効化・セキュリティ設定 (CMDB用リバースプロキシ含む)
RUN a2enmod rewrite ssl headers authz_host auth_basic proxy proxy_http \
    && a2dissite 000-default default-ssl \
    && printf "ServerTokens Prod\nServerSignature Off\n" > /etc/apache2/conf-available/security-hardening.conf \
    && a2enconf security-hardening \
    && mkdir -p /var/www/certbot/.well-known/acme-challenge /etc/apache2/auth

# 更新済みSSL証明書を反映するための日次Apacheリロード
RUN printf "0 4 * * * root /usr/sbin/apache2ctl graceful >/dev/null 2>&1\n" > /etc/cron.d/apache-ssl-reload \
    && chmod 0644 /etc/cron.d/apache-ssl-reload

COPY apache-site.conf.template /etc/apache2/sites-available/open-audit.conf.template
COPY cmdb-site.conf.template /etc/apache2/sites-available/cmdb.conf.template
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

WORKDIR /usr/local/open-audit

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
