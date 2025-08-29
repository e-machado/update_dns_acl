#!/usr/bin/env python3

import psycopg2
import subprocess
from typing import Union
from fastapi import FastAPI
from starlette.responses import Response

app = FastAPI()


# Configuração do banco de dados
DB_HOST = "servidor"
DB_USER = "usuario"
DB_PASS = "senha"
DB_NAME = "banco"
TABLE_NAME = "esquema.ip_permitido"
COLUMN_NAME = "client_ip"

BIND_CONFIG = "/etc/bind/named.conf.allow"

@app.get("/")
def exec_all():
    ips = get_allowed_ips()
    update_acl(ips)
    return Response(status_code=204)

def get_allowed_ips():
    """Consulta os IPs permitidos no banco de dados"""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASS,
            dbname=DB_NAME
        )
        cur = conn.cursor()
        cur.execute(f"SELECT {COLUMN_NAME} FROM {TABLE_NAME};")
        ip_list = [row[0] for row in cur.fetchall()]
        cur.close()
        conn.close()
        return ip_list
    except Exception as e:
        print(f"Erro ao conectar ao banco: {e}")
        return []

def update_acl(ip_list):
    """Atualiza a ACL do BIND com a nova lista de IPs"""
    try:
        with open(BIND_CONFIG, "w") as acl_file:
            acl_file.write(" acl blocked_clients { any; };  # Todos os outros clientes cairão aqui {\n") 
            acl_file.write("acl allowed_clients {\n")
            for ip in ip_list:
                acl_file.write(f"    {ip};\n")
            acl_file.write("};\n")
        
        # Reiniciar o BIND para aplicar as alterações
        subprocess.run(["systemctl", "reload", "bind9"], check=True)
        print("ACL atualizada e BIND reiniciado.")
    except Exception as e:
        print(f"Erro ao atualizar a ACL: {e}")
