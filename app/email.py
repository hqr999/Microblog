from flask import render_template
from flask_mail import Message
from app import mail,flask_app


def envia_email(assunto, remetentes, destinatarios, text_body, html_body):
    msg = Message(subject=assunto, sender=remetentes, recipients=destinatarios)
    msg.body = text_body
    msg.html = html_body
    mail.send(msg)


def envia_email_redef_senha(user):
    token = user.get_reset_pwd_token()
    envia_email(
        "[Microblog] Redefina sua Senha",
        remetentes=flask_app.config["ADMINS"][0],
        destinatarios=[user.email],
        text_body=render_template("email/redefinir_senha.txt", user=user, token=token),
        html_body=render_template("email/redefinir_senha.html", user=user, token=token),
    )
