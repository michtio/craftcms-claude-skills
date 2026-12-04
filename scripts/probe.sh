#!/bin/sh
# Run a PHP file against the pinned test database only, through DDEV, and print which engine answered.
#
#   sh scripts/probe.sh [--project DIR] <file.php>
#
# Pin: DIR/phpunit.xml, else DIR/phpunit.xml.dist, sets CRAFT_DB_DATABASE and the value differs from the dev
# database (CRAFT_DB_DATABASE in DIR/.env, else DIR/.ddev/.env.web, else `db`). Otherwise one `refused:` line
# and exit 2, with nothing run. The file is relative to DIR and stays inside it. The exit code is ddev's.

refuse() {
    echo "refused: $1"
    exit 2
}

project=.
if [ "$1" = "--project" ] && [ $# -ge 2 ]; then
    project=$2
    shift 2
fi
[ $# -eq 1 ] || refuse "usage: probe.sh [--project DIR] <file.php>"
file=$1

case "/$file/" in
    */../*) refuse "$file leaves the project" ;;
esac
case "$file" in
    /*) refuse "$file must be relative to the project" ;;
esac
[ -f "$project/$file" ] || refuse "$file is not a file in the project"

xml=
for candidate in phpunit.xml phpunit.xml.dist; do
    if [ -f "$project/$candidate" ]; then
        xml=$project/$candidate
        break
    fi
done
[ -n "$xml" ] || refuse "no pinned test database: neither phpunit.xml nor phpunit.xml.dist exists"

pin=$(sed -n 's/.*<env[[:space:]][[:space:]]*name="CRAFT_DB_DATABASE"[[:space:]][[:space:]]*value="\([^"]*\)".*/\1/p' "$xml" | head -n 1)
[ -n "$pin" ] || refuse "no pin: $xml does not set CRAFT_DB_DATABASE"

dev=
for envfile in "$project/.env" "$project/.ddev/.env.web"; do
    if [ -f "$envfile" ]; then
        dev=$(sed -n 's/^[[:space:]]*\(export[[:space:]][[:space:]]*\)\{0,1\}CRAFT_DB_DATABASE=\(.*\)$/\2/p' "$envfile" | head -n 1 | tr -d "\"'\r")
        [ -n "$dev" ] && break
    fi
done
[ -n "$dev" ] || dev=db
[ "$pin" != "$dev" ] || refuse "the pin $pin equals the dev database, so it is not a test database"

statement="echo 'engine: ' . Craft::\$app->getDb()->getDriverName() . PHP_EOL; require '/var/www/html/$file';"

cd "$project" || refuse "cannot enter $project"
exec ddev exec --dir /var/www/html env "CRAFT_DB_DATABASE=$pin" php craft exec "$statement"
