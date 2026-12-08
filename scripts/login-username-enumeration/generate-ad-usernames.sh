#!/bin/bash

INPUT_FILE="users_raw.txt"
OUTPUT_FILE="Brute.txt"
FQDN="@raz0rblack.thm"

echo "administrator${FQDN}" > "$OUTPUT_FILE"
echo "guest${FQDN}" >> "$OUTPUT_FILE"

while read -r first_name last_name; do
    [ -z "$first_name" ] && continue
    
    first_initial="${first_name:0:1}"
    
    first_lower=$(echo "$first_name" | tr '[:upper:]' '[:lower:]')
    last_lower=$(echo "$last_name" | tr '[:upper:]' '[:lower:]')
    first_init_lower=$(echo "$first_initial" | tr '[:upper:]' '[:lower:]')
    
    echo "${first_lower}.${last_lower}${FQDN}" >> "$OUTPUT_FILE"
    echo "${first_lower}${last_lower}${FQDN}" >> "$OUTPUT_FILE"
    echo "${first_init_lower}${last_lower}${FQDN}" >> "$OUTPUT_FILE"
    echo "${first_init_lower}-${last_lower}${FQDN}" >> "$OUTPUT_FILE"
    echo "${first_init_lower}.${last_lower}${FQDN}" >> "$OUTPUT_FILE"
done < "$INPUT_FILE"

RESULTS=$(wc -l < "$OUTPUT_FILE")
echo "Generated $RESULTS usernames."
