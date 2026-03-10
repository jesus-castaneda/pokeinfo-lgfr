import requests
import sqlite3
import time

DB_NAME = "leafgreen_dex.db"

GEN_3_TYPES = ['normal', 'fire', 'water', 'electric', 'grass', 'ice', 'fighting', 
               'poison', 'ground', 'flying', 'psychic', 'bug', 'rock', 'ghost', 
               'dragon', 'dark', 'steel']

def setup_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create all tables in one go
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS pokemon (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            type_1 TEXT,
            type_2 TEXT
        );
        
        CREATE TABLE IF NOT EXISTS moves (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        
        CREATE TABLE IF NOT EXISTS pokemon_moves (
            pokemon_id INTEGER,
            move_id INTEGER,
            level_learned INTEGER,
            learn_method TEXT,
            PRIMARY KEY (pokemon_id, move_id, learn_method),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id),
            FOREIGN KEY (move_id) REFERENCES moves (id)
        );

        CREATE TABLE IF NOT EXISTS pokemon_weaknesses (
            pokemon_id INTEGER,
            defending_type TEXT,
            damage_multiplier REAL,
            PRIMARY KEY (pokemon_id, defending_type),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id)
        );
    """)
    conn.commit()
    return conn

def fetch_type_chart():
    print("Fetching Gen 3 type chart...")
    chart = {}
    for type_name in GEN_3_TYPES:
        res = requests.get(f"https://pokeapi.co/api/v2/type/{type_name}").json()
        relations = {t: 1.0 for t in GEN_3_TYPES}
        
        damage_data = res['damage_relations']
        
        if 'past_damage_relations' in res and len(res['past_damage_relations']) > 0:
             for past in res['past_damage_relations']:
                 if past['generation']['name'] in ['generation-i', 'generation-ii', 'generation-iii', 'generation-iv', 'generation-v']:
                     damage_data = past['damage_relations']
                     break

        for weak_to in damage_data['double_damage_from']:
            if weak_to['name'] in relations: relations[weak_to['name']] = 2.0
        for resists in damage_data['half_damage_from']:
            if resists['name'] in relations: relations[resists['name']] = 0.5
        for immune_to in damage_data['no_damage_from']:
            if immune_to['name'] in relations: relations[immune_to['name']] = 0.0
            
        chart[type_name] = relations
        time.sleep(0.1)
    return chart

def build_database(conn, type_chart):
    cursor = conn.cursor()
    print("Extracting all data for LeafGreen...")
    
    for pokemon_id in range(1, 152): 
        response = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_id}")
        data = response.json()
        name = data['name']
        
        # --- 1. TYPES & WEAKNESSES ---
        type_1, type_2 = None, None
        actual_types = data['types']
        
        if data['past_types']:
            for past in data['past_types']:
                if past['generation']['name'] in ['generation-i', 'generation-ii', 'generation-iii', 'generation-iv', 'generation-v']:
                    actual_types = past['types']
                    break
        
        for t in actual_types:
            if t['slot'] == 1: type_1 = t['type']['name']
            if t['slot'] == 2: type_2 = t['type']['name']

        cursor.execute("INSERT OR REPLACE INTO pokemon (id, name, type_1, type_2) VALUES (?, ?, ?, ?)", 
                       (pokemon_id, name, type_1, type_2))
        
        for attack_type in GEN_3_TYPES:
            multiplier = type_chart[type_1][attack_type]
            if type_2:
                multiplier *= type_chart[type_2][attack_type]
                
            if multiplier != 1.0:
                cursor.execute("""
                    INSERT OR REPLACE INTO pokemon_weaknesses (pokemon_id, defending_type, damage_multiplier) 
                    VALUES (?, ?, ?)
                """, (pokemon_id, attack_type, multiplier))

        # --- 2. MOVESETS ---
        for move_entry in data['moves']:
            move_name = move_entry['move']['name']
            move_id = int(move_entry['move']['url'].rstrip('/').split('/')[-1])
            
            for version_detail in move_entry['version_group_details']:
                if version_detail['version_group']['name'] == 'firered-leafgreen':
                    level = version_detail['level_learned_at']
                    method = version_detail['move_learn_method']['name']
                    
                    cursor.execute("INSERT OR IGNORE INTO moves (id, name) VALUES (?, ?)", (move_id, move_name))
                    cursor.execute("""
                        INSERT OR REPLACE INTO pokemon_moves (pokemon_id, move_id, level_learned, learn_method) 
                        VALUES (?, ?, ?, ?)
                    """, (pokemon_id, move_id, level, method))

        print(f"Loaded {name.capitalize()} (Types, Weaknesses, and Movesets)")
        conn.commit()
        time.sleep(0.2) 

if __name__ == "__main__":
    connection = setup_database()
    chart = fetch_type_chart()
    build_database(connection, chart)
    connection.close()
    print("Complete! The ultimate LeafGreen database is ready.")