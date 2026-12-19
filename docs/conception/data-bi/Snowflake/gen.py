import pandas as pd, glob, os
S=["CREATE DATABASE IF NOT EXISTS SMARTSUPPLY_DW;","CREATE SCHEMA IF NOT EXISTS SMARTSUPPLY_DW.BI;","USE SCHEMA SMARTSUPPLY_DW.BI;",
"CREATE OR REPLACE FILE FORMAT ff_csv TYPE=CSV SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='\"' EMPTY_FIELD_AS_NULL=TRUE;","CREATE OR REPLACE STAGE stg FILE_FORMAT=ff_csv;"]
C=[];F=[];pk={}
for p in sorted(glob.glob('out/*.csv')):
    n=os.path.basename(p)[:-4]; df=pd.read_csv(p); cols=[]
    for c,t in df.dtypes.items():
        k=str(t); ty='DATE' if c=='date_complete' else 'BOOLEAN' if k=='bool' else 'INTEGER' if k.startswith('int') else 'DECIMAL(14,2)' if k.startswith('float') else 'VARCHAR(250)'
        cols.append(f'  {c} {ty}')
    cols.append(f'  PRIMARY KEY ({df.columns[0]})')
    if n.startswith('DIM'): pk[df.columns[0]]=n
    S.append(f'CREATE OR REPLACE TABLE {n} (\n'+',\n'.join(cols)+'\n);'); C.append(f'COPY INTO {n} FROM @stg/{n}.csv.gz;')
    if n.startswith('FAIT'): F+=[f'ALTER TABLE {n} ADD FOREIGN KEY ({c}) REFERENCES {pk[c]}({c});' for c in df.columns[1:] if c in pk]
open('sql/01_ddl.sql','w').write('\n'.join(S+F)+'\n')
open('sql/02_load.sql','w').write('USE SCHEMA SMARTSUPPLY_DW.BI;\n-- Depuis SnowSQL : PUT file:///CHEMIN/out/*.csv @stg;\n'+'\n'.join(C)+'\n')
