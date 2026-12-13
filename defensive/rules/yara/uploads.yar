rule BB_PHP_In_Image_Upload {
    meta:
        description = "Review an apparent image containing a PHP opening tag"
        scope = "Untrusted image upload quarantine"
        reference = "CWE-434"
    strings:
        $php = "<?php" ascii nocase
    condition:
        (uint16(0) == 0xd8ff or uint32(0) == 0x474e5089 or
         uint32(0) == 0x38464947) and $php
}

rule BB_Private_Key_In_Public_Artifact {
    meta:
        description = "Review private key delimiters in material intended for publication"
        scope = "Staged public files"
        reference = "CWE-200"
    strings:
        $begin = /-----BEGIN (RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----/
        $end = /-----END (RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----/
    condition:
        $begin and $end and @begin < @end
}
