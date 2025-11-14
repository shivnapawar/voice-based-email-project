import speech_recognition as sr
import smtplib
import difflib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from bs4 import BeautifulSoup
import email
import imaplib
from gtts import gTTS
import pyglet
import os, time
import re

def speak(text):
    print(f"[SPEAKING]: {text}")
    try:
        tts = gTTS(text=text, lang='en')
        filename = "temp.mp3"
        tts.save(filename)
        music = pyglet.media.load(filename, streaming=False)
        music.play()
        time.sleep(music.duration)
        os.remove(filename)
    except Exception as e:
        print(f"Speech error: {e}")

def listen(prompt, retries=3, timeout=8):
    r = sr.Recognizer()
    r.energy_threshold = 200
    r.dynamic_energy_threshold = True
    with sr.Microphone() as source:
        speak(prompt)
        print(f"🎙️ Listening for: {prompt} ...")
        r.adjust_for_ambient_noise(source, duration=0.8)
        for _ in range(retries):
            try:
                audio = r.listen(source, timeout=timeout)
                print("Processing audio...")
                text = r.recognize_google(audio)
                print("You said:", text)
                return text
            except sr.WaitTimeoutError:
                print("⚠️ Timeout. Please speak louder or closer to the mic.")
                speak("I didn't hear anything. Please speak louder or closer to the mic.")
            except sr.UnknownValueError:
                print("😕 Didn't catch that, please repeat.")
                speak("Didn't catch that, please repeat.")
            except sr.RequestError as e:
                print(f"⚠️ Speech service error: {e}")
                speak("There was an issue with the speech service.")
                return ""
        speak("Voice input failed too many times. Please try again.")
        return ""

def clean_email(raw):
    raw = raw.lower().replace(" at ", "@").replace(" dot ", ".").replace(" underscore ", "_").replace(" dash ", "-")
    raw = raw.replace(" ", "")
    return raw

def get_confirmation(prompt, retries=3):
    YES_VARIANTS = ["yes", "yeah", "yep", "haan", "sahi", "theek", "correct", "ok", "okay", "yess", "yesh", "move on"]
    NO_VARIANTS = ["no", "nope", "nah", "nahi", "galat", "wrong", "repeat"]
    while retries > 0:
        speak(prompt)
        confirmation = listen(prompt)
        confirmation = confirmation.strip().lower()
        print(f"Raw confirmation recognized: {confirmation}")

        for yes_word in YES_VARIANTS:
            if difflib.SequenceMatcher(None, confirmation, yes_word).ratio() > 0.8:
                print("YES confirmed✅")
                return True
        for no_word in NO_VARIANTS:
            if difflib.SequenceMatcher(None, confirmation, no_word).ratio() > 0.8:
                print("NO confirmed❌")
                return False
        retries -= 1
        speak("Didn't catch that, please repeat.")
    return False

def listen_email(who=""):
    while True:
        speak(f"Please say your {who} email address")
        print(f"Say your {who} email")
        raw_input = listen(f"Say your {who} complete email ID now")
        if not raw_input:
            speak("No input detected, please try again.")
            continue
        email_address = clean_email(raw_input)
        print("Cleaned email:", email_address)
        confirmation = get_confirmation(f"You said {email_address}. Is this correct? Say yes or no")
        if confirmation:
            return email_address
        # If not confirmed, loop again for new email

def listen_password():
    while True:
        speak("Please say your password now.")
        print("Say your complete password.")
        raw_input = listen("Say your complete password now")
        if not raw_input:
            speak("No input detected, please try again.")
            continue
        password = raw_input.strip()
        confirmation = get_confirmation("You said your password. Is this correct? Say yes or no")
        if confirmation:
            return password
        else:
            speak("Okay, please say your password again.")

speak("Project: Voice based Email for visually impaired.")

login = os.getlogin()
print("You are logged in as:", login)
print("1. Compose a mail.")
speak("Option 1. Compose a mail.")
print("2. Check your inbox.")
speak("Option 2. Check your inbox.")

choice_text = listen("Please say one for compose or two for inbox")

if '1' in choice_text or 'one' in choice_text.lower():
    msg_body = listen("What is your message?")
    if not msg_body:
        speak("No message detected, aborting.")
        exit()

    recipient = listen_email("recipient")
    sender = listen_email("sender")
    password = listen_password()
    subject = listen("What is the subject of your email?")
    if not subject:
        subject = "(No Subject)"

    message = MIMEMultipart()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.attach(MIMEText(msg_body, "plain"))

    try:
        mail = smtplib.SMTP('smtp.gmail.com', 587)
        mail.starttls()
        mail.login(sender, password)
        mail.sendmail(sender, recipient, message.as_string())
        mail.quit()
        print("✅ Mail sent successfully!")
        speak("Congrats! Your mail has been sent.")
    except smtplib.SMTPAuthenticationError:
        print("❌ Login failed. Check your email or app password.")
        speak("Login failed. Check your email or app password.")
    except Exception as e:
        print(f"⚠️ Error sending mail: {e}")
        speak("An error occurred while sending the mail.")

elif '2' in choice_text or any(x in choice_text.lower() for x in ['two', 'to', 'tu']):
    unm = listen_email("login")
    psw = listen_password()
    try:
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(unm, psw)
        stat, total = mail.select('Inbox')
        total_mails = int(total[0])
        print("Total mails:", total_mails)
        speak(f"You have {total_mails} mails in your inbox.")

        unseen = mail.search(None, 'UNSEEN')
        unseen_count = len(unseen[1][0].split())
        print("Unseen mails:", unseen_count)
        speak(f"You have {unseen_count} unseen mails.")

        result, data = mail.uid('search', None, "ALL")
        inbox_list = data[0].split()
        latest_email_uid = inbox_list[-1]
        result2, email_data = mail.uid('fetch', latest_email_uid, '(RFC822)')
        raw_email = email_data[0][1]
        email_message = email.message_from_bytes(raw_email)

        from_addr = email_message['From']
        subject = email_message['Subject']
        print("From:", from_addr)
        print("Subject:", subject)
        speak(f"From {from_addr}. Subject: {subject}")

        body = ""
        if email_message.is_multipart():
            for part in email_message.walk():
                ctype = part.get_content_type()
                cdisp = str(part.get("Content-Disposition"))
                if ctype == "text/plain" and "attachment" not in cdisp:
                    body = part.get_payload(decode=True).decode(errors="ignore")
                    break
                elif ctype == "text/html" and "attachment" not in cdisp:
                    html = part.get_payload(decode=True).decode(errors="ignore")
                    body = BeautifulSoup(html, "html.parser").get_text()
                    break
        else:
            ctype = email_message.get_content_type()
            if ctype == "text/plain":
                body = email_message.get_payload(decode=True).decode(errors="ignore")
            elif ctype == "text/html":
                html = email_message.get_payload(decode=True).decode(errors="ignore")
                body = BeautifulSoup(html, "html.parser").get_text()

        print("Body:", body)
        speak(f"Email body: {body[:300]}") # speak first 300 chars
        mail.close()
        mail.logout()
    except imaplib.IMAP4.error:
        print("❌ Login failed. Check your email or app password.")
        speak("Login failed. Check your email or app password.")
    except Exception as e:
        print(f"⚠️ Error fetching mails: {e}")
        speak("An error occurred while fetching mails.")
else:
    print("No valid input detected.")
    speak("No valid input detected.")
