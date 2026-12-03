
import urllib
import pandas as pd
from sqlalchemy import create_engine

def get_db_connection():

    #  Connection Details
    server = f"DESKTOP-I1TO15Q\SQLEXPRESS"  # Or "localhost\\SQLEXPRESS" if using SQL Server Express
    database = "midbelt_corn_stress"
    driver = "ODBC Driver 17 for SQL Server"  

    #  Build Connection String
    params = urllib.parse.quote_plus(
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"  # Required for ODBC Driver 18 on local self-signed certs
    )

    #  Create Engine with fast_executemany for speed
    engine = create_engine(
        f"mssql+pyodbc:///?odbc_connect={params}",
        fast_executemany=True
    )


    return engine

