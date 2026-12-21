from flask_mail import Message 
from app import mail 

def envia_email(assunto, remetentes, destinatarios,text_body, html_body):
    msg = Message(assunto, sender=remetentes,recipients=destinatarios)
    msg.body = text_body
    msg.html = html_body
    mail.send(msg)
