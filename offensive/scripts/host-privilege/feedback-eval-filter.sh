#!/bin/bash
read feedback
if [[ "$feedback" != *"\`"* && "$feedback" != *")"* && "$feedback" != *"\$("* \
    && "$feedback" != *"|"* && "$feedback" != *"&"* && "$feedback" != *";"* \
    && "$feedback" != *""* && "$feedback" != *"!"* && "$feedback" != *"\\"* ]]; then
    eval "echo $feedback"
fi
