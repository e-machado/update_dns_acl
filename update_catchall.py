import re
import psycopg2
import subprocess
import datetime

# Configuração do banco de dados
DB_CONFIG = {
    "dbname": "Banco",
    "user": "usuário",
    "password": "Senha",
    "host": "servidor",
    "port": "5432"
}

# Nome da tabela e coluna que contém os domínios
TABELA = "esquema.dominios"
COLUNA_DOMINIO = "dominio"
COLUNA_STAR = "star"

# Arquivo de saída
ARQUIVO_SAIDA = "/var/cache/bind/db.catchall"

# Executa o nslookup e captura os IPs IPv4
def obter_ips(dominio):
    try:
        resultado = subprocess.run(["nslookup", dominio, "172.16.4.74"], capture_output=True, text=True)
        #print(resultado) # Debug saída nslookup
        linhas = resultado.stdout.split("\n")
        ips = []
        ipv4_pattern = re.compile(r'Address: (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})$')
        for linha in linhas:
            match = ipv4_pattern.search(linha.strip())
            if match:
                ips.append(match.group(1))
                #print(ips)
        return ips
    except Exception as e:
        print(f"Erro ao resolver {dominio}: {e}")
        return []

# Obtém os domínios do banco de dados
def obter_dominios():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute(f"SELECT {COLUNA_DOMINIO}, {COLUNA_STAR} FROM {TABELA}")
        dominios = [(row[0], row[1]) for row in cur.fetchall()] # Retorna uma lista de tuplas (dominio, star)
        #print(dominios) #debug leitura do banco
        cur.close()
        conn.close()
        return dominios
    except Exception as e:
        print(f"Erro ao conectar ao banco: {e}")
        return []

# Gera o conteúdo do arquivo
def gerar_arquivo():
    data_serial = datetime.datetime.utcnow().strftime("%Y%m%d00")
    conteudo = f"""$ORIGIN .
$TTL 60
@   IN  SOA ns1.local. root.local. (
         {data_serial} ; Serial
         60         ; Refresh
        300        ; Retry
        3600       ; Expire
        1800       ; Minimum TTL
 )

@                                       IN  NS  ns1.local.
ns1                                     IN  A   <ip local>
*                                       IN  A   <ip local>  
*.com                                   IN  A   <ip local>  
*.br                                    IN  A   <ip local>
caronte.(DNS)                           A   <ip local>
<pagina de autenticação>                CNAME   <servidor web>
<pagina de integração >                 CNAME   <Servidore web>.
<nome servidor web>                     A   <ip servidor web>
www.google.com.                         A   <ip local>
clients2.google.com.                    A   <ip local>
clients3.google.com.                    A   <ip local>
clients4.google.com.                    A   <ip local>
optimizationguide-pa.googleapis.com.    A   <ip local>
connectivitycheck.gstatic.com.          A   <ip local>
connectivitycheck.android.com.          A   <ip local>
connectivitycheck.platform.hicloud.com  A   <ip local>
"""

    dominios = obter_dominios()
    
    for dominio, star in dominios:
        ips = obter_ips(dominio)
        for ip in ips:
            dominio_formatado = f"*.{dominio}" if star else dominio
            conteudo += f"{dominio_formatado:<40} IN  A  {ip}\n"

    with open(ARQUIVO_SAIDA, "w") as f:
        f.write(conteudo)

    print(f"Arquivo '{ARQUIVO_SAIDA}' gerado com sucesso! em {data_serial}")

# Reiniciar o BIND para aplicar as alterações
    subprocess.run(["systemctl", "reload", "bind9"], check=True)
    print("catchall atualizada e BIND reiniciado.")


# Executa o script
if __name__ == "__main__":
    gerar_arquivo()
