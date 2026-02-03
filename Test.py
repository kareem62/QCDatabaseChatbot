import pyodbc
import json
import os

server = '10.20.17.150,1466'
database = 'QC_Portal'
username = 'Qc_user'
password = 'Qcte$tdbuser'

connection_string = """
DRIVER={ODBC Driver 17 for SQL Server};
SERVER=10.20.17.150,1466;
DATABASE=QC_Portal;
UID=Qc_user;
PWD=Qcte$tdbuser;
Encrypt=yes;
TrustServerCertificate=yes;
"""

try:
    conn = pyodbc.connect(connection_string)
    print("Connection successful!")

    cursor = conn.cursor()
    # Join wiki_articles with wiki_main_sections and wiki_sub_sections to get names
    cursor.execute("""
      SELECT
        a.[content],
        ms.[name] AS main_section_name,
        ss.[name] AS sub_section_name
      FROM [QC_Portal].[dbo].[wiki_articles] a
      LEFT JOIN [QC_Portal].[dbo].[wiki_main_sections] ms ON a.[main_section_id] = ms.[id]
      LEFT JOIN [QC_Portal].[dbo].[wiki_sub_sections] ss ON a.[sub_section_id] = ss.[id]
    """)

    rows = cursor.fetchall()
    result = []
    for row in rows:
        item = {
            "main_section_name": row.main_section_name if row.main_section_name else "",
            "sub_section_name": row.sub_section_name if row.sub_section_name else "",
            "content": row.content if row.content else ""
        }
        result.append(item)

    # JSON text: one JSON object per row (pretty-printed array)
    json_text = json.dumps(result, ensure_ascii=False, indent=2)

    # Write to JSON file in same folder as this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, "wiki_articles.json")
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(json_text)
    print("JSON saved to:", json_path)

    cursor.close()
    conn.close()

except pyodbc.Error as e:
    print("Database error:", e)
