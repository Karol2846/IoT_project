import os
import json
from flask import Flask, request, jsonify, render_template
from openai import OpenAI

app = Flask(__name__)

client = OpenAI(
    base_url='http://localhost:11434/v1',
    api_key='ollama',
)

latest_data = {
    "raw": {"info": "No data simulated yet"},
    "advice": "Waiting for simulation..."
}


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/latest-advice')
def get_latest_advice():
    return jsonify(latest_data)


@app.route('/trigger-demo')
def trigger_demo_read():
    try:
        with open('example.json', 'r') as f:
            data = json.load(f)

        latest_data["raw"] = data

        advice = get_advice_from_llm(data)
        latest_data["advice"] = advice

        print(f"Symulacja: {data} | Wygenerowano (EN): {advice}")
        return jsonify({"status": "success", "new_advice": advice})

    except FileNotFoundError:
        print("BŁĄD: Nie znaleziono pliku 'example.json'")
        return jsonify({"status": "error", "message": "example.json not found"}), 404
    except Exception as e:
        print(f"Błąd przetwarzania dema: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


def get_advice_from_llm(data):
    temp = data.get('temperature')
    humidity = data.get('humidity')

    prompt = f"""
    Sensor data: Temperature is {temp}°C and Humidity is {humidity}%.
    Generate one short (1-2 sentences) observation or tip for a person in this room.
    """

    try:
        completion = client.chat.completions.create(
            model="phi3:mini",
            messages=[
                {"role": "system", "content": "You are a concise IoT assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=60,
            temperature=0.7
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        print(f"Błąd API (Ollama): {e}")
        return "Error generating advice. (Is Ollama running?)"


# --- Uruchomienie serwera ---
if __name__ == '__main__':
    # Uruchom na 0.0.0.0, aby było widoczne w sieci (na potrzeby dema może być 127.0.0.1)
    app.run(host='127.0.0.1', port=5000, debug=True)