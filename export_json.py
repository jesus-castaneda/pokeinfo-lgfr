import sqlite3
import json
import os

DB_PATH = "leafgreen_dex.db"
OUTPUT_PATH = "frontend/public/pokemon_data.json"

GEN_3_TYPES = ['normal', 'fire', 'water', 'electric', 'grass', 'ice', 'fighting', 
               'poison', 'ground', 'flying', 'psychic', 'bug', 'rock', 'ghost', 
               'dragon', 'dark', 'steel']

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def export_to_json():
    print(f"Exporting exactly 151 Pokémon from {DB_PATH} to {OUTPUT_PATH}...")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Fetch all Pokemon
    cursor.execute("SELECT id, name, type_1, type_2 FROM pokemon ORDER BY id ASC")
    all_pokemon = []
    
    for row in cursor.fetchall():
        pokemon_id = row["id"]
        pokemon_data = dict(row)
        
        # 2. Add Weaknesses
        weaknesses = {t: 1.0 for t in GEN_3_TYPES}
        cursor.execute("SELECT defending_type, damage_multiplier FROM pokemon_weaknesses WHERE pokemon_id = ?", (pokemon_id,))
        for w_row in cursor.fetchall():
            weaknesses[w_row["defending_type"]] = w_row["damage_multiplier"]
            
        pokemon_data["weaknesses"] = weaknesses
        
        # 3. Add Moves
        cursor.execute("""
            SELECT m.name, pm.level_learned, pm.learn_method 
            FROM pokemon_moves pm 
            JOIN moves m ON pm.move_id = m.id 
            WHERE pm.pokemon_id = ?
        """, (pokemon_id,))
        
        moves = [dict(m_row) for m_row in cursor.fetchall()]
        
        level_up_moves = [m for m in moves if m["learn_method"] == "level-up"]
        level_up_moves.sort(key=lambda x: x["level_learned"])
        
        other_moves = [m for m in moves if m["learn_method"] != "level-up"]
        other_moves.sort(key=lambda x: x["name"])
        
        pokemon_data["moves"] = {
            "level_up": level_up_moves,
            "other": other_moves
        }
        
        all_pokemon.append(pokemon_data)

    conn.close()
    
    # Write to JSON file
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, 'w') as f:
        json.dump(all_pokemon, f, indent=2)
        
    print(f"Successfully exported data for {len(all_pokemon)} Pokémon!")

if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        print(f"Error: {DB_PATH} not found.")
    else:
        export_to_json()
