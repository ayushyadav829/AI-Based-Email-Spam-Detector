"""Creates modern_emails.csv: modern genuine notifications (login alerts, shared datasets, OTPs...)
and modern phishing/scam emails. The old Enron data has none of these, so the model needs them.
Run once:  python make_modern_data.py"""
import random
import pandas as pd

random.seed(7)
names = ["Ayush", "Priya", "Rahul", "Neha", "Aman", "Sneha", "Rohan", "Kavya", "Isha", "Karan"]
devices = ["Windows device", "iPhone", "Android phone", "Chrome on Windows", "MacBook", "Samsung Galaxy phone"]
cities = ["Gwalior, India", "Delhi, India", "Bhopal, India", "Mumbai, India", "Pune, India", "Jaipur, India"]
datasets = ["email spam classification", "titanic survival", "house price prediction", "student marks", "sms spam collection"]
topics = ["Machine Learning lab", "DBMS assignment", "Python project", "Data Structures quiz", "AI mini project"]
courses = ["AI and ML", "Database Systems", "Computer Networks", "Operating Systems"]
days = ["Monday", "Tuesday", "Friday", "30 November", "5 December"]
sites = ["Medium", "Kaggle", "Coursera", "Stack Overflow", "GitHub"]
months = ["October", "November", "September"]
banks = ["SBI", "HDFC", "ICICI", "Axis", "PNB"]
prizes = ["a new iPhone 15", "Rs 25,00,000", "a brand new car", "1 lakh cash prize", "a Samsung laptop"]
words = ["secure", "verify", "login", "support", "update", "official"]
tlds = ["xyz", "top", "info", "click", "online"]
gifts = ["iPhone", "Amazon gift card", "Netflix subscription", "PlayStation 5"]
items = ["Python course", "college fee", "online test series", "monthly subscription"]

ham = [
 "Subject: New login to Instagram from a {dev}\nHi {n}, we noticed a new login to your Instagram account from a {dev} near {c}. If this was you, you can safely ignore this email. If this wasn't you, you can secure your account from the Instagram app settings.",
 "Subject: Security alert\nYour Google Account was just signed in to from a new {dev}. {n}, if this was you, you don't need to do anything. If not, we'll help you secure your account.",
 "Subject: {n2} shared a dataset with you\n{n2} has shared the dataset {ds} with you on Kaggle. You can find it under Your Work, Shared with you.",
 "Subject: [GitHub] A new SSH key was added to your account\nHi {n}, a new public key was added to your account. Visit your settings to review your keys.",
 "Subject: New assignment: {t}\nYour teacher posted a new assignment in {co}. The due date is {d}. Open Google Classroom to view the details.",
 "Subject: Your verification code is {num}\nUse this code to verify your sign in. The code expires in 10 minutes. Do not share this code with anyone.",
 "Subject: {n2} viewed your profile\n{n2} and {k} other people viewed your profile this week. See who is looking at you.",
 "Subject: Invitation: {t} review on {d} at 3pm\nYou have been invited to a meeting. Join with Google Meet. Please reply to confirm if you can attend.",
 "Subject: Your order has shipped\nHi {n}, your order #{num} has shipped and will arrive by {d}. Track your package from the Orders page.",
 "Subject: Payment received\nWe received your payment of Rs {amt} for {it}. Your receipt is attached to this email. Thank you.",
 "Subject: Milestone evaluation result\nDear student, your submission for {t} has been evaluated. Please check the portal for marks and remarks.",
 "Subject: Your weekly digest from {site}\nHere are the top posts of this week on {site}. You are receiving this because you subscribed. You can unsubscribe any time from your settings.",
 "Subject: Reset your password\nWe received a request to reset your password. Use the button to choose a new one. If you didn't ask for this, you can ignore this email.",
 "Subject: Your monthly account statement\nYour statement for {m} is ready. Log in to net banking through the official app to download it. We never ask for your password over email.",
 "Subject: notes for tomorrow\nhi {n2}, sharing the notes for tomorrow's lab. can you bring the file? thanks, {n}",
 "Subject: Your Snapchat security code\nYour Snapchat login code is {num}. Do not share this code with anyone. If you didn't request it, you can ignore this email.",
 "Subject: {n2} added you as a friend on Snapchat\nHi {n}, {n2} added you on Snapchat. Open the app to accept the request and start sending Snaps.",
 "Subject: New login to your Snapchat account\nWe noticed a login to your Snapchat account from a {dev} near {c}. If this was you, no action is needed. If not, please change your password in the app.",
 "Subject: Verify your email for Discord\nHi {n}, welcome to Discord! Please verify your email address to start chatting with friends and communities.",
 "Subject: Your Spotify receipt\nThanks for your payment of Rs {amt}. Your Premium plan is active until {d}. You can manage your plan in your account settings.",
 "Subject: New sign-in to Netflix\nSomeone signed in to your Netflix account on a {dev}. If this was you, enjoy watching. If not, sign out of all devices from your account page.",
 "Subject: New video from {site}\n{site} just uploaded a new video you may like. Watch now on YouTube. You received this because you subscribed to the channel.",
 "Subject: Top posts for you this week\nHere are the trending posts from your communities on Reddit. You can change your email preferences any time in settings.",
 "Subject: Your Swiggy order is on the way\nHi {n}, your order #{num} is being prepared and will arrive in 30 minutes. Track your delivery in the app.",
 "Subject: Your ride receipt\nThanks for riding, {n}. Your trip total was Rs {amt}. Rate your driver in the app.",
 "Subject: New jobs matching your profile\nHere are {k} new internships for AI and ML that match your profile. Apply before {d}.",
 "Subject: Payment of Rs {amt} successful\nYour UPI payment of Rs {amt} to {n2} was successful. Transaction ID {num}. This is an automated message.",
 "Subject: {n2} started following you on Instagram\n{n2} is now following you. Open Instagram to follow back.",
 "Subject: Microsoft account security info\nA security code was requested for your Microsoft account. Your code is {num}. If you didn't request this, you can ignore this email.",
 "Subject: Your Colab notebook was shared\n{n2} shared the notebook {ds} with you. Open it in Google Colab to view or edit.",
]
spam = [
 "Subject: URGENT: Your {b} account will be blocked\nDear customer, your KYC is pending. Update your details immediately at http://{b}-kyc-update.{tld}/login or your account will be blocked in 24 hours.",
 "Subject: Congratulations! You won {p}\nYou have been selected as the lucky winner of {p}. To claim, pay a small processing fee of Rs {amt} and send your bank details. Click http://claim-{w}.{tld} now!!!",
 "Subject: Instagram: verify your account now\nYour account violated our community policy and will be permanently deleted in 24 hours. Verify your password immediately at http://instagram-verify-{w}.{tld} to avoid deletion.",
 "Subject: Your Google account will be deleted\nConfirm your password within 24 hours at http://google-secure-{w}.{tld} or lose all your data permanently.",
 "Subject: Earn Rs {amt} daily from home\nNo experience needed. Just 2 hours a day. Limited seats, message us on WhatsApp +91 {num} now to start earning today!",
 "Subject: Double your bitcoin in 24 hours\nSend {k} BTC to our wallet and receive double back. Guaranteed returns, 100% risk free. Offer ends tonight, act now!!!",
 "Subject: Your parcel is on hold\nA package could not be delivered. Pay a customs fee of Rs {k} at http://parcel-{w}.{tld} within 12 hours or it will be returned.",
 "Subject: Instant loan approved without documents\nGet a loan up to Rs {amt} in 5 minutes, no credit check. Click here to apply now. Limited time offer, 0% interest!!!",
 "Subject: You have received a free {g}\nClaim your free {g} now. Just complete a short survey and enter your card details. Hurry, only a few left!!!",
 "Subject: Snapchat account locked\nYour Snapchat account has been locked for suspicious activity. Verify your password immediately at http://snapchat-unlock-{w}.{tld} or it will be deleted.",
 "Subject: Netflix payment failed\nYour payment method was declined and your account will be cancelled today. Update your card details now at http://netflix-billing-{w}.{tld}.",
 "Subject: Your Spotify Premium free for life\nClaim lifetime free Premium now. Enter your card details to verify your age. Limited offer, click now!!!",
 "Subject: Get 10000 followers instantly\nBuy real Instagram followers and likes, 100% guaranteed, cheap price. Order now on WhatsApp +91 {num}.",
 "Subject: Your Paytm KYC expired\nYour wallet will be blocked today. Complete KYC at http://paytm-kyc-{w}.{tld} and enter your OTP and card number.",
 "Subject: Invoice #{num} payment failed\nYour payment of Rs {amt} failed. Click http://billing-{w}.{tld} to update your card details immediately or your service will be cancelled.",
]

def fill(t):
    return t.format(n=random.choice(names), n2=random.choice(names), dev=random.choice(devices),
                    c=random.choice(cities), ds=random.choice(datasets), t=random.choice(topics),
                    co=random.choice(courses), d=random.choice(days), site=random.choice(sites),
                    m=random.choice(months), b=random.choice(banks), p=random.choice(prizes),
                    w=random.choice(words), tld=random.choice(tlds), g=random.choice(gifts),
                    it=random.choice(items), num=random.randint(100000, 999999),
                    amt=random.choice([499, 1500, 25000, 5000, 50000, 999]), k=random.randint(3, 99))

rows = [(fill(random.choice(ham)), "ham") for _ in range(700)] + \
       [(fill(random.choice(spam)), "spam") for _ in range(420)]
df = pd.DataFrame(rows, columns=["text", "label"]).drop_duplicates()
df.to_csv("modern_emails.csv", index=False)
print(df.label.value_counts().to_dict(), "rows saved to modern_emails.csv")
