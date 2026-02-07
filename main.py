import customtkinter as ctk
from PIL import Image
import requests
import time
import threading
import re
import os
from bs4 import BeautifulSoup

API_KEY = "" # Grok API key here
current_co2 = 0.0
user_name = ""
last_form_data = ""

def binary_search(target, lis):
    lower = 0
    upper = len(lis) - 1
    while lower <= upper:
        middle = (lower + upper) // 2
        if lis[middle] < target:
            lower = middle + 1
        elif lis[middle] > target:
            upper = middle - 1
        else:
            return middle + 1 # tie breaker position because you have same score as somebody else
    return lower + 1 # returns position for your score if there is no tie breaker

def scrape_carbon_data():
    try:
        url = "https://www.epa.gov/ghgemissions/inventory-us-greenhouse-gas-emissions-and-sinks"
        page = requests.get(url, timeout=5)
        soup = BeautifulSoup(page.content, "html.parser")
        paragraphs = soup.find_all('p', limit=3)
        return " ".join([p.text for p in paragraphs])
    except:
        return ""

def open_eco_chat():
    chat_window = ctk.CTkToplevel(app)
    chat_window.title("EcoAI Chat")
    chat_window.geometry("400x500")
    chat_window.attributes("-topmost", True)
    ctk.CTkLabel(chat_window, text="Chat Mode:").pack(pady=(10, 0))
    mode_var = ctk.StringVar(value="Sciency")
    ctk.CTkOptionMenu(chat_window, values=["Sciency", "Pirate", "Cowboy", "Robot"], variable=mode_var).pack(pady=5)
    chat_box = ctk.CTkTextbox(chat_window, width=350, height=300)
    chat_box.pack(pady=10)
    chat_entry = ctk.CTkEntry(chat_window, placeholder_text="Ask about reducing carbon...", width=350)
    chat_entry.pack(pady=5)

    def send_chat():
        user_msg = chat_entry.get()
        if not user_msg: return
        chat_box.insert("end", f"You: {user_msg}\n\n")
        chat_entry.delete(0, 'end')
        mode = mode_var.get()
        sys_prompts = {
            "Sciency": "You are a professional environmental scientist. Use data and technical terms.",
            "Pirate": "You are a seafaring pirate obsessed with saving the blue oceans. Talk like a pirate!",
            "Cowboy": "You are a rough-and-tumble rancher caring for the land. Use cowboy slang.",
            "Robot": "You are a carbon-neutral android. Speak in logical, robotic patterns."
        }
        def get_reply():
            context = scrape_carbon_data() if mode == "Sciency" else ""
            reply = hackclub_ai(user_msg, f"{sys_prompts[mode]} Context: {context}")
            app.after(0, lambda: chat_box.insert("end", f"EcoAI: {reply}\n\n"))
        threading.Thread(target=get_reply).start()
    ctk.CTkButton(chat_window, text="Send to EcoAI", command=send_chat, fg_color="#228B22").pack(pady=5)

def save_to_file():
    global user_name, current_co2
    if not user_name: return
    data = {}
    if os.path.exists("data.txt"):
        with open("data.txt", "r") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) == 2: data[parts[0]] = float(parts[1])
    data[user_name] = current_co2
    with open("data.txt", "w") as f:
        for name, score in data.items(): f.write(f"{name}:{score}\n")

def open_leaderboard():
    lb_window = ctk.CTkToplevel(app)
    lb_window.title("Leaderboard")
    lb_window.geometry("300x400")
    lb_window.attributes("-topmost", True)
    scores_list = []
    if os.path.exists("data.txt"):
        with open("data.txt", "r") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) == 2: scores_list.append((parts[0], float(parts[1])))
    
    scores_list.sort(key=lambda x: x[1])
    just_scores = [x[1] for x in scores_list]
    user_rank = binary_search(current_co2, just_scores) if user_name else "N/A"

    rank_text = "RANKINGS (Lower is better)\n\n"
    for i, (name, score) in enumerate(scores_list):
        rank_text += f"{i+1}. {name}: {score} kg\n"

    display = ctk.CTkTextbox(lb_window, width=250, height=300)
    display.pack(pady=10)
    display.insert("insert", rank_text)
    ctk.CTkLabel(lb_window, text=f"Your Predicted Rank: {user_rank}", font=("Arial", 14, "bold")).pack(pady=5)

def hackclub_ai(prompt, system_content, retries=3):
    if not prompt.strip(): return "0"
    if not API_KEY.startswith("gsk_"): return "Key Error"
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "system", "content": system_content}, {"role": "user", "content": prompt}], "temperature": 0.1} 
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=30)
            return response.json()["choices"][0]["message"]["content"].strip()
        except:
            if attempt < retries - 1: time.sleep(1)
            else: return "Error"

def open_calc_window():
    calc_window = ctk.CTkToplevel(app)
    calc_window.title("Emission Form")
    calc_window.geometry("350x650") 
    calc_window.attributes("-topmost", True) 
    fields = ["Weekly Car Miles", "Monthly Electricity (kWh)", "Diet Type", "Flight Hours/Year", "Weekly Trash Bags", "Heating Type"]
    entries = []
    for field in fields:
        ctk.CTkLabel(calc_window, text=f"{field}:").pack(pady=(5, 0))
        e = ctk.CTkEntry(calc_window)
        e.pack(pady=5)
        entries.append(e)

    def submit_form():
        global last_form_data
        last_form_data = ", ".join([f"{fields[i]}: {entries[i].get()}" for i in range(len(fields))])
        calc_window.destroy()
        CarbonDisplay.configure(text="Calculating...")
        
        sys_msg = (
            "You are a precise carbon calculator. Calculate annual kg CO2 using these factors: "
            "Car: 0.4kg per mile (x52); Electricity: 0.4kg per kWh (x12); "
            "Diet (Annual): Vegan=1500, Veggie=1700, Meat=2500; "
            "Flights: 250kg per hour; Trash: 50kg per bag (x52). "
            "Output ONLY the final total number."
        )
        threading.Thread(target=lambda: run_ai_task(last_form_data, sys_msg, False)).start()
        
    ctk.CTkButton(calc_window, text="Calculate Now", command=submit_form, fg_color="#023020").pack(pady=25)

def run_ai_task(prompt, system_msg, is_reduction=False):
    global current_co2
    raw_response = hackclub_ai(prompt, system_msg)
    numbers = re.findall(r"[-+]?\d*\.\d+|\d+", raw_response.replace(',', ''))
    val = float(numbers[-1]) if numbers else 0.0
    if is_reduction:
        current_co2 = round(max(0, current_co2 - val), 2)
        textbox.insert("insert", f"Action Result: -{val} kg/yr\nNew Total: {current_co2} kg\n\n")
    else:
        current_co2 = round(val, 2)
        textbox.insert("insert", f"Initial Footprint: {current_co2} kg\n\n")
    save_to_file()
    app.after(0, lambda: CarbonDisplay.configure(text=f"{current_co2} kg CO2"))

def handle_submit():
    if not Entry.get(): return
    CarbonDisplay.configure(text="Adjusting...")
    
    
    sys_msg = (
        "Estimate ANNUAL kg CO2 saved for this action. "
        "Reference: Switching to LEDs saves ~100kg; Recycling saves ~50kg; "
        "One less meat meal/week saves ~150kg. "
        "Output ONLY the numeric value of savings."
    )
    threading.Thread(target=lambda: run_ai_task(f"Profile: {last_form_data}\nAction: {Entry.get()}", sys_msg, True)).start()
    Entry.delete(0, 'end')

def show_main_ui():
    login_frame.pack_forget()
    Label1.place(x=130, y=30); Entry.place(x=180, y=80); textbox.place(x=150, y=130); CarbonDisplay.place(x=150, y=300)
    Button1.place(x=180, y=350); Button3.place(x=180, y=390); Button2.place(x=175, y=430); ButtonChat.place(x=180, y=470)

def show_login_screen():
    loading_frame.pack_forget()
    global login_frame, name_entry
    login_frame = ctk.CTkFrame(master=app, fg_color="#e8f4ea", width=500, height=500)
    login_frame.pack(fill="both", expand=True)
    ctk.CTkLabel(login_frame, text="Welcome! Please enter your name:", font=("Arial", 16), text_color="#023020").place(relx=0.5, rely=0.4, anchor="center")
    name_entry = ctk.CTkEntry(login_frame, width=200)
    name_entry.place(relx=0.5, rely=0.5, anchor="center")
    def login_action():
        global user_name
        user_name = name_entry.get()
        if user_name: show_main_ui()
    ctk.CTkButton(login_frame, text="Start Journey", command=login_action, fg_color="#023020").place(relx=0.5, rely=0.6, anchor="center")

app = ctk.CTk()
app.geometry("500x530")
app.configure(fg_color="#e8f4ea")
loading_frame = ctk.CTkFrame(master=app, fg_color="#e8f4ea", width=500, height=500)
loading_frame.pack(fill="both", expand=True)
try:
    leaf_image = ctk.CTkImage(light_image=Image.open("leaf.png"), size=(80, 80))
    ctk.CTkLabel(loading_frame, image=leaf_image, text="").place(relx=0.5, rely=0.3, anchor="center")
except: pass
loading_label = ctk.CTkLabel(loading_frame, text="Initializing...", font=("Arial", 20, "bold"), text_color="#023020")
loading_label.place(relx=0.5, rely=0.45, anchor="center")
progress_bar = ctk.CTkProgressBar(loading_frame, orientation="horizontal", mode="indeterminate", progress_color="#228B22")
progress_bar.place(relx=0.5, rely=0.55, anchor="center"); progress_bar.start()

CarbonDisplay = ctk.CTkLabel(app, text="0 kg CO2", font=("Arial", 24, "bold"), text_color="#023020")
Button1 = ctk.CTkButton(app, text="Quick Ask", corner_radius=32, fg_color="#023020", border_color="#b8d8be", border_width=3, hover_color="#228B22", command=handle_submit)
Button2 = ctk.CTkButton(app, text="Calculate Emissions",corner_radius=32, fg_color="#023020", border_color="#b8d8be", border_width=3, hover_color="#228B22", command=open_calc_window)
Button3 = ctk.CTkButton(app, text="Emission Ranking", corner_radius=32, fg_color="#023020", border_color="#b8d8be", border_width=3, hover_color="#228B22", command=open_leaderboard)
ButtonChat = ctk.CTkButton(app, text="Chat with EcoAI", corner_radius=32, fg_color="#023020", border_color="#b8d8be", border_width=3, hover_color="#228B22", command=open_eco_chat)
Entry = ctk.CTkEntry(app, placeholder_text="Ask a question",border_color="#023020", border_width=3,text_color="#228B22", width=140)
textbox = ctk.CTkTextbox(app, width=200,border_color="#023020", border_width=3,text_color="#228B22", height=150)
Label1 = ctk.CTkLabel(app, text="Wondering how to reduce your footprint?")

app.after(3000, show_login_screen)
app.mainloop()