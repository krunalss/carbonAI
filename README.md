# 🌍 carbonAI: AI-Powered Carbon Footprint Calculator

[![tests](https://github.com/krunalss/carbonAI/actions/workflows/tests.yml/badge.svg)](https://github.com/krunalss/carbonAI/actions/workflows/tests.yml)  

**carbonAI** is a **FastAPI-based web application** that calculates a user's **carbon footprint** based on daily activities and provides **AI-generated recommendations** to reduce it. The application is powered by **Groq LLM API (OpenAI gpt-oss-120b)** for intelligent insights and deployed on **Hugging Face Spaces** using **Docker**.

**🔗 Live demo:** https://huggingface.co/spaces/krunalss/carbonAI

## 📸 Screenshots

**Enter your daily activities**

![Calculator form](docs/screenshots/calculator.png)

**A loading screen while the AI works, then your results as swipeable cards** (footprint → you vs average → #1 source → real-world terms → AI tips → your potential)

![Results as swipeable cards](docs/screenshots/results.png)

<sub>The recommendation text in the results screenshot is sample output; in the app it is generated live by the LLM.</sub>

---

## 🚀 Features  

✅ **Carbon Footprint Calculation**  
- Estimates emissions from **electricity usage, LPG, waste, transportation, and diet**.  
- Uses **scientific emission factors** for accurate calculations.  

✅ **AI-Powered Recommendations**  
- Provides **personalized suggestions** to reduce emissions, returned as structured JSON with an estimated daily saving for each tip.  
- Classifies footprint as **low, medium, or high** and adapts advice accordingly.  

✅ **Interactive Web Interface**  
- Users input their daily activities in an **intuitive form**.  
- Results are shown as **full-screen, swipeable cards** (like reels or stories) with count-up numbers and animated charts: your footprint, how you compare with the India and world averages, your #1 source, real-world equivalents (km driven, trees, phone charges), one AI tip per card, and how much the tips could save you.  

✅ **FastAPI Backend & Hugging Face Deployment**  
- Built using **FastAPI** for high performance.  
- Deployed on **Hugging Face Spaces** using **Docker**.  

---

## 🛠️ Tech Stack  

- **Backend:** FastAPI  
- **Frontend:** Jinja2 + Bootstrap  
- **AI Model:** `openai/gpt-oss-120b` via the Groq API (set `GROQ_MODEL` to use another [Groq model](https://console.groq.com/docs/models))  
- **Deployment:** Hugging Face Spaces (Docker)  
- **Python Version:** `3.12.7-slim`  

---

## 🔧 Installation & Local Setup  


### **1️⃣ Clone the Repository**  
```bash
git clone https://github.com/krunalss/carbonAI.git
cd carbonAI
```

### **2️⃣ Create a Virtual Environment (Optional)**
```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate  # Windows
```

### **3️⃣ Install Dependencies**
```bash
pip install -r requirements.txt
```

### **4️⃣ Set Up Environment Variables**
Create a .env file in the root directory and add your Groq API key:

```bash
GROQ_API_KEY=your_groq_api_key
# Optional, defaults to openai/gpt-oss-120b
GROQ_MODEL=openai/gpt-oss-120b
```

### **5️⃣ Run the Application Locally**
```bash
uvicorn app:app --host 127.0.0.1 --port 7860 --reload
```
Open your browser and visit: http://127.0.0.1:7860/

## **🌐 Deployment on Hugging Face Spaces**

**Automatic:** every push to `main` runs the tests and then deploys to the Space via [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml). One-time setup: create a Hugging Face token with **write** access, then add it to this GitHub repo as the Actions secret `HF_TOKEN`.

**Manual (first-time setup of your own Space):**

1️⃣ Create a new Space on Hugging Face: Hugging Face Spaces.

2️⃣ Select Docker as the runtime environment.

3️⃣ Push the Code to the Hugging Face repository:

```bash
git init
git add .
git commit -m "Deploying carbonAI on Hugging Face"
git remote add origin https://huggingface.co/spaces/your-username/your-space-name
git push origin main
```

4️⃣ Add your Groq API key as a secret: in the Space, open **Settings → Variables and secrets → New secret**, name it `GROQ_API_KEY` and paste a key from https://console.groq.com/keys. Then restart the Space.

5️⃣ Hugging Face will automatically build and deploy your FastAPI app.

If the key is missing or invalid, the app still shows the footprint and replaces the AI tips with a short "unavailable" notice. The error is written to the Space logs.

### **🧪 Running the Tests**
The footprint maths lives in `calculator.py` and is unit tested; the API tests mock the Groq call, so no API key is needed.
```bash
pip install -r requirements-dev.txt
pytest
```
GitHub Actions runs the same tests on every push and pull request.

### **🐳 Docker Deployment (Local Testing)**
If you want to test using Docker, build and run the container:
```bash
docker build -t carbonai .
docker run -p 7860:7860 -e GROQ_API_KEY=your_groq_api_key carbonai
```

### **🏆 Contributors**
[Krunal Shambharkar](https://github.com/krunalss) - Developer & AI Engineer
🙌 Open to collaborations! Feel free to contribute or suggest improvements.

### **📄 License**
This project is licensed under the MIT License.

# **🌱 "The greatest threat to our planet is the belief that someone else will save it." – Robert Swan**

