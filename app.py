import os
from flask import Flask, request, jsonify, render_template
from openai import OpenAI

# --- Konfiguracja ---
app = Flask(__name__)

# === ZMIANA: Konfiguracja klienta OpenAI do łączenia z LOKALNĄ OLLAMĄ ===
client = OpenAI(
    base_url='http://localhost:11434/v1',  # Standardowy adres serwera Ollama
    api_key='ollama',  # Ollama wymaga dowolnego stringa, 'ollama' jest ok
)
# ======================================================================

latest_data = {
    "raw": {"temperature": 0, "humidity": 0, "pressure": 0},
    "advice": "Oczekiwanie na pierwsze dane z ESP32..."
}


@app.route('/')
def index():
    return render_template('index.html')


# --- API dla frontendu (JavaScript będzie tu pukał) ---
@app.route('/api/latest-advice')
def get_latest_advice():
    return jsonify(latest_data)


# --- Webhook dla ESP32 ---
@app.route('/esp-webhook', methods=['POST'])
def handle_esp_data():
    try:
        data = request.get_json()

        # if 'temperature' not in data or 'humidity' not in data:
        #     return jsonify({"status": "error", "message": "Missing data"}), 400

        latest_data["raw"] = data

        # Wywołanie LLM
        advice = get_advice_from_llm(data)
        latest_data["advice"] = advice

        print(f"Odebrano dane: {data} | Wygenerowano poradę: {advice}")
        return jsonify({"status": "success"}), 200

    except Exception as e:
        print(f"Błąd przetwarzania: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


def get_advice_from_llm(data):

    prompt = f"""
    Dane z czujnika: Temperatura: {data.get('temperature')}°C, Wilgotność: {data.get('humidity')}%.
    Wygeneruj krótką (1-2 zdania) poradę dla domownika.
    """

    try:
        completion = client.chat.completions.create(
            # === ZMIANA: Użyj modelu pobranego przez Ollamę ===
            model="phi3:mini",
            # ================================================
            messages=[
                {"role": "system", "content": "Jesteś asystentem IoT. Mów krótko i na temat."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=60,
            temperature=0.7
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        print(f"Błąd API (Ollama): {e}")
        return "Błąd podczas generowania porady. (Sprawdź, czy Ollama działa)"


# --- Uruchomienie serwera ---
if __name__ == '__main__':
    # Uruchom na 0.0.0.0 aby serwer był dostępny w sieci lokalnej (dla ESP32)
    app.run(host='0.0.0.0', port=5000, debug=True)