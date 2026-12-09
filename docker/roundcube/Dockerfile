FROM roundcube/roundcubemail:latest-apache

RUN a2enmod headers

COPY docker/roundcube/security-headers.conf \
     /etc/apache2/conf-enabled/zz-security-headers.conf

COPY docker/roundcube/security-php.ini \
     /usr/local/etc/php/conf.d/zz-security.ini
