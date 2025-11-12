import socket
import threading
import json
import struct
import datetime
import sys

PORT = 50000
clients = {}
messages = []

# ---------------------------------------------
# Monta mensagem no protocolo
# ---------------------------------------------
def build_message(cmd, data):
    payload = json.dumps(data).encode()
    header = struct.pack('!BBH', cmd, 1, len(payload))
    return header + payload

# ---------------------------------------------
# Envia mensagem para todos os clientes
# ---------------------------------------------
def broadcast(cmd, data):
    msg = build_message(cmd, data)
    for username, c in list(clients.items()):
        try:
            c.sendall(msg)
        except:
            print(f"[ERRO] Falha ao enviar mensagem para {username}")

# ---------------------------------------------
# Thread para cada cliente
# ---------------------------------------------
def handle_client(sock):
    username = None
    addr = sock.getpeername()

    print(f"[NOVA CONEXÃO] {addr[0]}:{addr[1]} conectou.")

    while True:
        try:
            header = sock.recv(4)
            if not header:
                break
            cmd, version, size = struct.unpack('!BBH', header)
            data = json.loads(sock.recv(size).decode())
        except Exception as e:
            print(f"[ERRO] Problema ao receber dados de {addr}: {e}")
            break

        # LOGIN
        if cmd == 1:
            username = data["username"]
            if username in clients:
                sock.sendall(build_message(200, {"message": "Username already taken"}))
                break
            clients[username] = sock
            sock.sendall(build_message(101, {"message": "Login successful!"}))
            broadcast(105, {"message": f"{username} entrou no chat!"})
            print(f"[LOGIN] {username} entrou no chat.")

        # GET_HISTORY
        elif cmd == 3:
            sock.sendall(build_message(103, {"messages": messages}))
            print(f"[HISTÓRICO] {username} pediu o histórico ({len(messages)} mensagens).")

        # POST_MESSAGE
        elif cmd == 2:
            msg_entry = {
                "author": username,
                "message": data["message"],
                "timestamp": datetime.datetime.utcnow().isoformat() + "Z"
            }
            messages.append(msg_entry)
            broadcast(102, msg_entry)
            print(f"[MSG] ({msg_entry['timestamp']}) {username}: {msg_entry['message']}")

        # LOGOUT
        elif cmd == 4:
            print(f"[LOGOUT] {username} saiu do chat.")
            break

    # desconexão
    if username in clients:
        del clients[username]
        broadcast(105, {"message": f"{username} saiu do chat."})
    sock.close()
    print(f"[DESCONECTADO] {addr[0]}:{addr[1]} desconectou.")

# ---------------------------------------------
# Função que permite o servidor enviar mensagens
# ---------------------------------------------
def server_console():
    while True:
        try:
            msg = input("")  # servidor digita no terminal
            if msg.strip() == "":
                continue
            msg_entry = {
                "author": "SERVER",
                "message": msg,
                "timestamp": datetime.datetime.utcnow().isoformat() + "Z"
            }
            messages.append(msg_entry)
            broadcast(102, msg_entry)
            print(f"[SERVIDOR → TODOS] {msg}")
        except EOFError:
            break
        except KeyboardInterrupt:
            print("\n[Encerrando servidor...]")
            sys.exit(0)

# ---------------------------------------------
# Código principal
# ---------------------------------------------
server_socket = socket.socket()
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind(('', PORT))
server_socket.listen()
print(f"Servidor ouvindo na porta {PORT}...")

# Thread para o console (envio de mensagens)
threading.Thread(target=server_console, daemon=True).start()

# Loop principal para aceitar conexões
while True:
    conn, addr = server_socket.accept()
    threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
