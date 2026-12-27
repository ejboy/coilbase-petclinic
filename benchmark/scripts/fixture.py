"""Compare the live PostgreSQL fixtures in one statement per database."""
import hashlib
import json
import os
import subprocess

COUNTS = dict(owners=10, pets=13, visits=4, vets=6, types=6, specialties=3, vet_specialties=5)


def checksum(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def postgres_fixture(database, user, password):
    # Reference the same unqualified relations as the applications. Ignore physical OIDs.
    tables = []
    for name in COUNTS:
        order = 'vet_id, specialty_id' if name == 'vet_specialties' else 'id'
        tables.append(f"'{name}', (SELECT jsonb_agg(to_jsonb(t) ORDER BY {order}) FROM {name} t)")
    relations = ', '.join(f"'{name}'::regclass" for name in COUNTS)
    sql = f"""
    WITH relations AS (
        SELECT oid, relname FROM pg_class WHERE oid IN ({relations})
    )
    SELECT jsonb_build_object(
        'rows', jsonb_build_object({', '.join(tables)}),
        'columns', (SELECT jsonb_agg(jsonb_build_array(r.relname, a.attname,
            format_type(a.atttypid, a.atttypmod), a.attnotnull, a.attidentity, a.attgenerated,
            a.attcollation::regcollation::text, pg_get_expr(d.adbin, d.adrelid))
            ORDER BY r.relname, a.attnum)
            FROM relations r JOIN pg_attribute a ON a.attrelid = r.oid
            LEFT JOIN pg_attrdef d ON d.adrelid = r.oid AND d.adnum = a.attnum
            WHERE a.attnum > 0 AND NOT a.attisdropped),
        'constraints', (SELECT jsonb_agg(jsonb_build_array(r.relname, c.conname,
            pg_get_constraintdef(c.oid), c.convalidated) ORDER BY r.relname, c.conname)
            FROM relations r JOIN pg_constraint c ON c.conrelid = r.oid),
        'indexes', (SELECT jsonb_agg(jsonb_build_array(pg_get_indexdef(i.indexrelid), i.indisvalid)
            ORDER BY pg_get_indexdef(i.indexrelid) COLLATE "C")
            FROM relations r JOIN pg_index i ON i.indrelid = r.oid),
        'settings', (SELECT jsonb_object_agg(name, setting) FROM pg_settings WHERE name IN
            ('server_version','server_encoding','lc_collate','lc_ctype','shared_buffers',
             'work_mem','max_connections','effective_cache_size','jit','random_page_cost')),
        'collation', (SELECT datcollate FROM pg_database WHERE datname=current_database()))
    """
    raw = subprocess.check_output(['psql', '-XwAt', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1',
                                   '-p', '5432', '-U', user, '-d', database, '-c', sql],
                                  text=True, env=dict(os.environ, PGPASSWORD=password, PGCLIENTENCODING='UTF8'))
    record = json.loads(raw)
    rows = record.pop('rows')
    if ({name: len(data or []) for name, data in rows.items()} != COUNTS or
            not any(r['id'] == 1 and r['last_name'] == 'Franklin' for r in rows['owners'])):
        raise ValueError('Unexpected PostgreSQL fixture in ' + database)
    return dict(tables={k: checksum(v) for k, v in rows.items()},
                settings=record.pop('settings'), collation=record.pop('collation'),
                schema={k: checksum(v) for k, v in record.items()})


if __name__ == '__main__':
    print(json.dumps(postgres_fixture('petclinic_aot_measure', 'petclinic_aot',
                                      os.environ['PETCLINIC_AOT_PASSWORD']), sort_keys=True))
