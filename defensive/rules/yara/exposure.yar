rule BB_WordPress_Database_Config {
    meta:
        description = "Review WordPress database settings in material staged for publication"
        scope = "Extracted text and configuration files"
    strings:
        $php = "<?php" nocase
        $name = /define\s*\(\s*["']DB_NAME["']\s*,/
        $user = /define\s*\(\s*["']DB_USER["']\s*,/
        $pass = /define\s*\(\s*["']DB_PASSWORD["']\s*,/
    condition:
        all of them
}

rule BB_Joomla_Database_Config {
    meta:
        description = "Review Joomla configuration fields in public artifacts"
        scope = "Extracted PHP configuration files"
    strings:
        $class = /class\s+JConfig\b/
        $user = /\$user\s*=/
        $pass = /\$password\s*=/
        $db = /\$db\s*=/
    condition:
        all of them
}

rule BB_SQL_Account_Export {
    meta:
        description = "Review SQL account data with credential fields"
        scope = "Uncompressed database exports and release artifacts"
    strings:
        $rows = /insert\s+into\s+[\x60"]?[a-z0-9_]{0,40}users?[\x60"]?[\s(]/ nocase
        $account = /\b(username|user_login)\b/ nocase
        $secret = /\b(password|user_pass|password_hash)\b/ nocase
    condition:
        $rows and $account and $secret
}

rule BB_Unix_Shadow_Export {
    meta:
        description = "Review a root password field and aging data in exported text"
        scope = "Staged backups or publication artifacts"
    strings:
        $record = /(^|[\r\n])root:\$(1|5|6|y)\$[.\/a-zA-Z0-9$=,]{8,}:[0-9]+:[0-9]*:[0-9]*:/
    condition:
        $record
}

rule BB_Armored_PGP_Private_Key {
    meta:
        description = "Review a paired private OpenPGP armor header and footer"
        scope = "Staged key material and backups"
    strings:
        $start = "-----BEGIN PGP PRIVATE KEY BLOCK-----"
        $end = "-----END PGP PRIVATE KEY BLOCK-----"
    condition:
        $start and $end and @start < @end
}
