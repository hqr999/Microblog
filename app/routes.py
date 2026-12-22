from flask import render_template, flash, redirect, url_for, request
from app import flask_app, database
from app.forms import EmptyForm, LoginForm, PostForm, RegistrationForm
from flask_login import current_user, login_user, logout_user, login_required
import sqlalchemy as sa 
from app.models import User, Post
from urllib.parse import urlsplit 
from datetime import datetime, timezone
from app.forms import EditorProfileForm
from app.forms import ResetPwdReqForm,ResetPwdForm
from app.email import envia_email, envia_email_redef_senha 

@flask_app.route("/", methods=['GET','POST'])
@flask_app.route("/index", methods=['GET','POST'])
@login_required
def index():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(body=form.post.data, author=current_user)
        database.session.add(post)
        database.session.commit()
        flash('Seu post já está no ar!')
        return redirect(url_for('index'))
    
    page = request.args.get('page',1,type=int)
    posts = database.paginate(current_user.following_posts(), page=page, per_page=flask_app.config['POSTS_PER_PAGE'],error_out=False)
    next_url = url_for('index', page=posts.next_num) \
            if posts.has_next else None 
    
    prev_url = url_for('index', page=posts.prev_num) \
            if posts.has_prev else None

    return render_template("index.html", title="Página Inicial",form=form,posts=posts.items, next_url=next_url, prev_url=prev_url)


@flask_app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = database.session.scalar(
            sa.select(User).where(User.username == form.username.data))
        if user is None or not user.check_pwd(form.password.data):
            flash('Senha ou Nome de Usuário inválido')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)
    return render_template('login.html',title='Entre', form=form)



@flask_app.route('/logout')
def logout():
    logout_user() 
    return redirect(url_for('index'))



@flask_app.route('/registrar', methods=['GET','POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_pwd(form.pwd.data)
        database.session.add(user)
        database.session.commit()
        flash('Parabéns, você registrou um novo usuário!')
        return redirect(url_for('login'))
    return render_template('register.html', title='Registrar',form=form)



@flask_app.route('/usuario/<username>')
@login_required
def user(username):
    user = database.first_or_404(sa.select(User).where(User.username == username))
    page = request.args.get('page',1,type=int)
    query = sa.select(Post).order_by(Post.timestamp.desc())
    posts = database.paginate(query, page=page,per_page=flask_app.config['POSTS_PER_PAGE'], error_out=False)
    next_url = url_for('user', username=user.username,page=posts.next_num) \
            if posts.has_next else None 
    prev_url = url_for('user',username=user.username,page=posts.prev_num) \
            if posts.has_prev else None 
    form = EmptyForm()
    return render_template('user.html',user=user,posts=posts.items,next_url=next_url,prev_url=prev_url,form=form)




@flask_app.before_request
def before_request():
    if current_user.is_authenticated:
        current_user.last_seen = datetime.now(timezone.utc)
        database.session.commit()


@flask_app.route('/editar_perfil', methods=['GET','POST'])
@login_required
def edit_profile():
    form = EditorProfileForm(current_user.username)
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.about_me = form.about_me.data
        database.session.commit()
        flash('Suas mudanças foram salvas')
        return redirect(url_for('edit_profile'))
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.about_me.data = current_user.about_me

    return render_template('edit_profile.html', title='Editar Perfil',form=form)



@flask_app.route('/follow/<username>', methods=['POST'])
@login_required
def follow(username):
    form = EmptyForm()

    if form.validate_on_submit():
        user = database.session.scalar(sa.select(User).where(User.username == username))
        if user is None:
            flash(f'Usuário {username} não encontrado.')
            return redirect(url_for('index'))
        if user == current_user:
            flash('Você não pode seguir a si mesmo!')
            return redirect(url_for('user',username=username))
        current_user.follow(user)
        database.session.commit()
        flash(f'Você está seguindo {username}')
        return redirect(url_for('user',username=username))
    else:
        return redirect(url_for('index'))



@flask_app.route('/unfollow/<username>')
@login_required
def unfollow(username):
    form = EmptyForm()
    if form.validate_on_submit():
        user = database.session.scalar(sa.select(User).where(User.username == username))
        if user is None:
            flash(f'Usuário {username} não encontrado.')
            return redirect(url_for('index'))
        if user == current_user:
            flash('Você não pode deixar de seguir a si mesmo!')
            return redirect(url_for('user',username=username))
        current_user.unfollow(user)
        database.session.commit()
        flash(f'Você está seguindo {username}')
        return redirect(url_for('user',username=username))
    else:
        return redirect(url_for('index'))


@flask_app.route('/explorar')
@login_required
def explore():
    page = request.args.get('page',1,type=int)
    query = sa.select(Post).order_by(Post.timestamp.desc())
    posts = database.paginate(query, page=page,per_page=flask_app.config['POSTS_PER_PAGE'], error_out=False)
    next_url = url_for('explore', page=posts.next_num) \
            if posts.has_next else None 
    prev_url = url_for('explore',page=posts.prev_num) \
            if posts.has_prev else None 

    return render_template('index.html',title='Explorar', posts=posts.items,next_url=next_url,prev_url=prev_url)


@flask_app.route('/requisicao_redefinir_senha',methods=['GET','POST'])
def requisicao_redefinir_senha():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = ResetPwdReqForm()
    if form.validate_on_submit():
        user = database.session.scalar(sa.select(User).where(User.email == form.email.data))
        if user:
            envia_email_redef_senha(user)
        flash('Chque seu email para ver as instruções de como redefinir sua senha')
        return redirect(url_for('login'))

    return render_template('requisicao_redefinir_senha.html',title='Redefinir a senha', form=form)



@flask_app.route('/redefinir_senha/<token>',methods=['GET','POST'])
def redefinir_senha(token):
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    user = User.verify_reset_pwd_token(token)
    if not user:
        return redirect(url_for('index'))
    form = ResetPwdForm()
    if form.validate_on_submit():
        user.set_pwd(form.pwd.data)
        database.session.commit()
        flash('Sua senha foi redefinida.')
        return redirect(url_for('login'))
    return render_template('redefinir_senha.html',form=form)
