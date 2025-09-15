# ==============================================================================
# 1. SETUP AND IMPORTS
# ==============================================================================
import pandas as pd
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from typing import Optional
import os

# ==============================================================================
# 2. DATA LOADING AND CLEANING
# ==============================================================================

def load_and_clean_data(file_path: str) -> Optional[pd.DataFrame]:
    """Loads, cleans, and prepares the Ayurvedic food dataset."""
    print(f"Attempting to load dataset from: {file_path}")
    if not os.path.exists(file_path):
        print(f"❌ ERROR: The file '{file_path}' was not found.")
        print(f"Please ensure '{os.path.basename(file_path)}' is in the same folder as this script.")
        return None
        
    try:
        column_names: list[str] = [
            'food_item', 'category', 'calories', 'protein_g', 'carbs_g', 'fat_g',
            'rasa_taste', 'virya_potency', 'guna_quality', 'vipaka_post_digestive',
            'dosha_suitability', 'notes'
        ]
        dataframe: pd.DataFrame = pd.read_csv(file_path, header=0, names=column_names, usecols=range(12), encoding='utf-8')
        print("✅ Dataset loaded successfully!")
    except Exception as e:
        print(f"❌ ERROR: An error occurred while reading the CSV file: {e}")
        return None

    # --- Data Cleaning Steps ---
    numeric_cols: list[str] = ['calories', 'protein_g', 'carbs_g', 'fat_g']
    for col in numeric_cols:
        dataframe[col] = pd.to_numeric(dataframe[col], errors='coerce')

    dataframe.dropna(subset=['food_item', 'dosha_suitability'], inplace=True)
    dataframe[numeric_cols] = dataframe[numeric_cols].fillna(0)
    dataframe.drop_duplicates(subset=['food_item'], keep='first', inplace=True)
    
    print("✅ Dataset cleaned and prepared.")
    return dataframe

# --- Robust File Path Logic ---
# This makes the script work reliably
script_dir = os.path.dirname(__file__) # Gets the directory where the script is
csv_file_name = "SIH_CSV_SHEET.csv"
full_csv_path = os.path.join(script_dir, csv_file_name)

dataset: Optional[pd.DataFrame] = load_and_clean_data(full_csv_path)
if dataset is None:
    exit()

# ==============================================================================
# 3. AI RECOMMENDATION LOGIC
# ==============================================================================

def advanced_recommendations(dosha: str, dataframe: pd.DataFrame, num_recommendations: int = 5, desired_virya: Optional[str] = None, disliked_rasa: Optional[str] = None) -> pd.DataFrame:
    """Recommends foods based on multiple Ayurvedic criteria."""
    
    dosha_cap: str = dosha.capitalize()
    
    good_for_dosha = (
        dataframe['dosha_suitability'].str.contains(f'Balances {dosha_cap[0]}', case=False, na=False) |
        dataframe['dosha_suitability'].str.contains(f'Excellent for {dosha_cap[0]}', case=False, na=False) |
        dataframe['dosha_suitability'].str.contains('Tridoshic', case=False, na=False)
    )
    bad_for_dosha = dataframe['dosha_suitability'].str.contains(f'Increases {dosha_cap[0]}', case=False, na=False)
    
    filtered_foods: pd.DataFrame = dataframe[good_for_dosha & ~bad_for_dosha]

    if desired_virya:
        filtered_foods = filtered_foods[filtered_foods['virya_potency'].str.contains(desired_virya, case=False, na=False)]

    if disliked_rasa:
        filtered_foods = filtered_foods[~filtered_foods['rasa_taste'].str.contains(disliked_rasa, case=False, na=False)]

    if filtered_foods.empty:
        return pd.DataFrame()

    if len(filtered_foods) < num_recommendations:
        num_recommendations = len(filtered_foods)
        
    return filtered_foods.sample(n=num_recommendations)

# ==============================================================================
# 4. FLASK API SETUP
# ==============================================================================

app: Flask = Flask(__name__)
CORS(app) 

@app.route("/")
def index() -> str:
    return "<h1>Ayurvedic AI Recommendation Service is running!</h1>"

@app.route("/api/recommendations", methods=['GET'])
def get_recommendations() -> Response:
    """API endpoint to get food recommendations."""
    
    dosha: Optional[str] = request.args.get('dosha')
    desired_virya: Optional[str] = request.args.get('virya')
    disliked_rasa: Optional[str] = request.args.get('rasa')
    
    if not dosha:
        return jsonify({"error": "A 'dosha' parameter is required."}), 400

    if dataset is None:
        return jsonify({"error": "Dataset not loaded. Please check server logs."}), 500

    recommendations_df: pd.DataFrame = advanced_recommendations(
        dosha=dosha,
        dataframe=dataset,
        desired_virya=desired_virya,
        disliked_rasa=disliked_rasa
    )
    
    result: list[dict] = recommendations_df.to_dict('records')
    return jsonify(result)

# ==============================================================================
# 5. RUN THE APPLICATION
# ==============================================================================

if __name__ == '__main__':
    app.run(debug=True, port=5001)
