import psycopg

try:
    conn = psycopg.connect("postgresql://postgres:postgres123@localhost:5433/whatsapp")
    print("Conexion exitosa!")
    conn.close()
except Exception as e:
    print(f"Error: {e}")
