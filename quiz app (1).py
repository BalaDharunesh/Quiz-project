import tkinter as tk
from tkinter import messagebox
import requests
import random
import html
import json
import os
import threading
import time

DATA_FILE = "user_data.json"

class QuizApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Quiz App")
        self.root.geometry("1024x768")
        self.root.config(bg="#282c34")

        self.user = None
        self.questions = []
        self.user_answers = []
        self.q_index = 0
        self.time_limit = 60
        self.remaining_time = self.time_limit
        self.timer_running = False

        self.build_login_screen()

    def build_login_screen(self):
        self.clear_root()
        frame = tk.Frame(self.root, bg="#282c34")
        frame.pack(pady=150)

        tk.Label(frame, text="Username:", font=("Helvetica", 16), fg="white", bg="#282c34").grid(row=0, column=0, pady=10)
        username_entry = tk.Entry(frame, font=("Helvetica", 16))
        username_entry.grid(row=0, column=1, pady=10)

        tk.Label(frame, text="Password:", font=("Helvetica", 16), fg="white", bg="#282c34").grid(row=1, column=0, pady=10)
        password_entry = tk.Entry(frame, show="*", font=("Helvetica", 16))
        password_entry.grid(row=1, column=1, pady=10)

        def login_signup():
            username = username_entry.get()
            password = password_entry.get()
            if not username or not password:
                messagebox.showwarning("Input Error", "Enter both fields")
                return

            users = self.load_users()
            if username in users:
                if users[username]["password"] == password:
                    self.user = username
                    self.start_quiz()
                else:
                    messagebox.showerror("Login Failed", "Incorrect password")
            else:
                users[username] = {"password": password, "progress": []}
                self.save_users(users)
                self.user = username
                messagebox.showinfo("Success", "Account created!")
                self.start_quiz()

        tk.Button(frame, text="Login / Signup", font=("Helvetica", 16), bg="#61dafb",
                  command=login_signup).grid(row=2, column=0, columnspan=2, pady=20)

    def start_quiz(self):
        self.questions = []
        self.user_answers = []
        self.q_index = 0
        self.clear_root()
        self.fetch_questions()

    def fetch_questions(self):
        try:
            url = "https://opentdb.com/api.php?amount=5&type=multiple"
            response = requests.get(url)
            data = response.json()
            for item in data["results"]:
                q = html.unescape(item["question"])
                correct = html.unescape(item["correct_answer"])
                incorrect = [html.unescape(opt) for opt in item["incorrect_answers"]]
                options = incorrect + [correct]
                random.shuffle(options)
                self.questions.append({
                    "question": q,
                    "options": options,
                    "answer": correct
                })
            self.load_question()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch questions.\n{e}")
            self.root.destroy()

    def load_question(self):
        if self.q_index < len(self.questions):
            self.clear_root()

            q = self.questions[self.q_index]
            self.remaining_time = self.time_limit
            self.timer_running = True

            self.question_label = tk.Label(self.root, text=q["question"], font=("Helvetica", 20, "bold"),
                                           fg="#61dafb", bg="#282c34", wraplength=900)
            self.question_label.pack(pady=50)

            self.option_buttons = []
            for i, option in enumerate(q["options"]):
                btn = tk.Button(self.root, text=option, font=("Helvetica", 16), width=40,
                                bg="#61dafb", fg="#282c34",
                                command=lambda opt=option: self.select_answer(opt))
                btn.pack(pady=10)
                self.option_buttons.append(btn)

            self.timer_label = tk.Label(self.root, text=f"Time left: {self.remaining_time} sec",
                                        font=("Helvetica", 16), fg="white", bg="#282c34")
            self.timer_label.pack(pady=20)

            threading.Thread(target=self.update_timer, daemon=True).start()
        else:
            self.show_summary()

    def update_timer(self):
        while self.remaining_time > 0 and self.timer_running:
            time.sleep(1)
            self.remaining_time -= 1
            self.timer_label.config(text=f"Time left: {self.remaining_time} sec")
        if self.remaining_time == 0 and self.timer_running:
            self.timer_running = False
            messagebox.showinfo("Time's up", "You ran out of time!")
            self.record_answer(None)
            self.q_index += 1
            self.load_question()

    def select_answer(self, selected_option):
        if self.timer_running:
            self.timer_running = False
            self.record_answer(selected_option)
            self.q_index += 1
            self.load_question()

    def record_answer(self, answer):
        self.user_answers.append(answer)

    def show_summary(self):
        self.clear_root()

        score = sum(1 for i, q in enumerate(self.questions) if self.user_answers[i] == q["answer"])

        tk.Label(self.root, text="Quiz Summary", font=("Helvetica", 28, "bold"),
                 fg="#282c34", bg="white").pack(pady=20)

        tk.Label(self.root, text=f"Score: {score} / {len(self.questions)}", font=("Helvetica", 20),
                 fg="#282c34", bg="white").pack(pady=10)

        frame = tk.Frame(self.root, bg="white")
        frame.pack(padx=30, pady=20, fill="both", expand=True)

        canvas = tk.Canvas(frame, bg="white")
        scrollbar = tk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="white")

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for i, q in enumerate(self.questions):
            q_text = f"Q{i+1}: {q['question']}"
            user_ans = self.user_answers[i] if self.user_answers[i] else "No Answer"
            correct_ans = q['answer']
            correct = user_ans == correct_ans

            tk.Label(scroll_frame, text=q_text, font=("Helvetica", 14, "bold"),
                     fg="#000", bg="white", wraplength=900, justify="left").pack(anchor="w", pady=(10, 0))
            tk.Label(scroll_frame, text=f"Your answer: {user_ans}", font=("Helvetica", 13),
                     fg="#28a745" if correct else "#dc3545", bg="white", justify="left").pack(anchor="w")
            tk.Label(scroll_frame, text=f"Correct answer: {correct_ans}", font=("Helvetica", 13),
                     fg="#000", bg="white", justify="left").pack(anchor="w")

        # Save user progress
        users = self.load_users()
        users[self.user]["progress"].append({
            "score": score,
            "total": len(self.questions),
            "answers": self.user_answers
        })
        self.save_users(users)

        btn_frame = tk.Frame(self.root, bg="white")
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="Retry Quiz", font=("Helvetica", 16),
                  bg="#28a745", fg="white", command=self.start_quiz).pack(side="left", padx=20)

        tk.Button(btn_frame, text="Logout", font=("Helvetica", 16),
                  bg="#ff5555", fg="white", command=self.build_login_screen).pack(side="left", padx=20)

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def load_users(self):
        if not os.path.exists(DATA_FILE):
            return {}
        with open(DATA_FILE, "r") as f:
            return json.load(f)


 
    def save_users(self, users):
        with open(DATA_FILE, "w") as f:
            json.dump(users, f, indent=4)


if __name__ == "__main__":
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()

