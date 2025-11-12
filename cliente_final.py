import socket, struct, json, threading, datetime
from dateutil.parser import isoparse 

# ---------------------------------------------
# Função que monta mensagens no formato do protocolo
# ---------------------------------------------
def montar_msg(cmd, dados):
    payload = json.dumps(dados).encode()
    header = struct.pack('!BBH', cmd, 1, len(payload))
    return header + payload

# ---------------------------------------------
# Thread que fica recebendo mensagens do servidor
# (roda em paralelo ao input do usuário)
# ---------------------------------------------
def receber(sock):
    def recv_all(n):
        data = b''
        while len(data) < n:
            parte = sock.recv(n - len(data))
            if not parte:
                return None
            data += parte
        return data

    while True:
        cab = recv_all(4)
        if not cab:
            break
        cmd, ver, tam = struct.unpack('!BBH', cab)
        payload = recv_all(tam)
        if not payload:
            break
        dados = json.loads(payload.decode())
        
        if cmd == 103:  # Histórico de mensagens
            print("\nHistórico de mensagens:")
            for mensagem in dados["messages"]:

                timestamp = mensagem["timestamp"]
                dt = isoparse(timestamp)
                formatted_time = dt.strftime("%d/%m/%Y %H:%M:%S")

                print(f"{formatted_time}")
                print(f"{mensagem['author']}: {mensagem['message']} \n")
        elif cmd == 102:  # Nova mensagem recebida
            timestamp = mensagem["timestamp"]
            dt = isoparse(timestamp)
            formatted_time = dt.strftime("%d/%m/%Y %H:%M:%S")


            print(f"{formatted_time}")
            print(f"{dados['author']}: {dados['message']}\n")
        elif cmd == 105:
            print(f">>>>> {dados['message']}\n")

        else:
            print(f"\n[CMD={cmd}] {json.dumps(dados, indent=2)}")





# ---------------------------------------------
# Código principal do cliente
# ---------------------------------------------
sock = socket.socket()
sock.connect(('146.164.53.233', 50000))  # conecta ao servidor local

# inicia a thread que fica ouvindo o servidor
threading.Thread(target=receber, args=(sock,), daemon=True).start()

# envia login e histórico
nome = input("Digite seu nome: ")
sock.sendall(montar_msg(1, {"username": nome}))  # LOGIN
sock.sendall(montar_msg(3, {}))                  # GET_HISTORY

# loop principal de envio de mensagens
while True:
    msg = input("")
    if msg.lower() == "sair":
        sock.sendall(montar_msg(4, {}))  # LOGOUT
        break
    sock.sendall(montar_msg(2, {"message": msg}))  # POST_MESSAGE 
sock.close()
