# old aggregator related code from server.py
# i moved it out because i lowk forgot we needed a separate agg container
# but some of this stuff will be useful to you christian
import socket
import struct
import numpy as np

NUM_CLIENTS = 3


def recv_exact(sock, n):
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("client disconnected")
        data += chunk
    return data


def recv_matrix(sock):
    rows, cols = struct.unpack("!II", recv_exact(sock, 8))
    return np.frombuffer(recv_exact(sock, rows * cols * 8), dtype="<i8").reshape(rows, cols)


agg = socket.socket()
agg.bind(("0.0.0.0", 5001))
agg.listen()

results = [None] * NUM_CLIENTS
for _ in range(NUM_CLIENTS):
    conn = agg.accept()[0]
    _, job_id = struct.unpack("!BI", recv_exact(conn, 5))  # RESULT header: type + job id
    results[job_id] = recv_matrix(conn)  # results arrive in any order, job id says where each strip of matrix goes
    conn.close()

print(np.vstack(results), flush=True)
