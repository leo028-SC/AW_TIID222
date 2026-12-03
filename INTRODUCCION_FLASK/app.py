#importamos libreria de flask
from flask import Flask, redirect, render_template, request, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

#configuracion de la conexion
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flaskdb'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password_hash"]

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")

            if session.get("rol", "").lower() in ["administrador", "admin"]:
                return redirect(url_for("admin"))

            return redirect(url_for("registro"))

        # Usar el rol seleccionado en el formulario (o buscar 'usuario' por defecto)
        id_rol = request.form.get("id_rol")
        if not id_rol:
            con.execute(
                "SELECT id_rol FROM roles WHERE LOWER(nombre) LIKE %s",
                ("%usuario%",)
            )
            rol = con.fetchone()
            id_rol = rol[0] if rol else 2

        # Generar hash de contraseña
        password_hash = generate_password_hash(password)

        # Insertar usuario
        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if session.get("rol", "").lower() in ["administrador", "admin"]:
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    con = mysql.connection.cursor()
    con.execute("SELECT id_rol, nombre FROM roles")
    conRoles = con.fetchall()
    con.close()

    return render_template("registro.html", listRoles=conRoles)


#Ruta de login para el inicio de sesión
@app.route("/login", methods=["GET", "POST"])
def login():

    #verificar si se enviaron los datos del formulario
    if request.method == "POST":

        #Recuperar el correo y contraseña ingresados
        correo = request.form["correo"]
        password = request.form["password_hash"]

        #crear un cursor para ejecutar consultas SQL
        cursor = mysql.connection.cursor()

        #Consulta SQL
        sql = """   
            SELECT
            usuarios.id,
            usuarios.nombre,
            usuarios.apellido_p,
            usuarios.apellido_m,
            usuarios.correo,
            usuarios.password_hash,
            roles.nombre
            FROM usuarios
            INNER JOIN roles
            ON usuarios.id_rol = roles.id_rol
            WHERE usuarios.correo = %s
        """
        #Vamos a ejecutar la consulta pasandole como parametro el correo
        cursor.execute(sql, (correo,))

        #Recuperar el primer registro encontrado
        usuario = cursor.fetchone()

        #Cerramos el cursor
        cursor.close()

        #vamos a comparar la contraseña con el hash generado anteriormente al registrar
        if usuario and check_password_hash(usuario[5], password):

            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = usuario[6]

            if session["rol"].lower() in ["admin", "administrador"]:
                return redirect(url_for("admin"))

            return redirect(url_for("usuario"))

        return render_template("login.html", error="Correo o contraseña incorrectos")

    return render_template("login.html")


#Ruta para el panel de administrador
@app.route("/admin")
def admin():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol", "").lower() not in ["administrador", "admin"]:
        return "Acceso denegado", 403

    # CONSULTAR TODOS LOS USUARIOS
    con = mysql.connection.cursor()

    con.execute("""
        SELECT usuarios.id,
            usuarios.nombre,
            usuarios.apellido_p,
            usuarios.apellido_m,
            usuarios.correo,
            IFNULL(roles.nombre, 'Sin rol')
        FROM usuarios
        LEFT JOIN roles
        ON usuarios.id_rol = roles.id_rol
    """)

    conUsuarios = con.fetchall()

    con.execute("SELECT id_rol, nombre FROM roles")
    conRoles = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session.get("nombre", ""),
        listUsers=conUsuarios,
        listRoles=conRoles
    )

#Ruta para el panel de usuario
@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    con = mysql.connection.cursor()
    con.execute("SELECT id, matricula, nombre, materia, calificacion FROM examen2doparcial.tb_calificaciones")
    conCalificaciones = con.fetchall()
    con.close()

    return render_template(
        "usuarios.html",
        nombre=session.get("nombre"),
        listCalificaciones=conCalificaciones
    )


@app.route("/calificaciones/guardar", methods=["POST"])
def guardar_calificacion():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    matricula = request.form["txtMatricula"]
    nombre = request.form["txtNombre"]
    materia = request.form["txtMateria"]
    calificacion = request.form["txtCalificacion"]

    con = mysql.connection.cursor()
    con.execute(
        "INSERT INTO examen2doparcial.tb_calificaciones (matricula, nombre, materia, calificacion) VALUES (%s, %s, %s, %s)",
        (matricula, nombre, materia, calificacion)
    )
    mysql.connection.commit()
    con.close()

    flash("La calificación fue agregada correctamente")
    return redirect(url_for("usuario"))


@app.route("/calificaciones/actualizar/<int:id>", methods=["POST"])
def actualizar_calificacion(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    matricula = request.form["txtMatricula"]
    nombre = request.form["txtNombre"]
    materia = request.form["txtMateria"]
    calificacion = request.form["txtCalificacion"]

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE examen2doparcial.tb_calificaciones SET matricula=%s, nombre=%s, materia=%s, calificacion=%s WHERE id=%s",
        (matricula, nombre, materia, calificacion, id)
    )
    mysql.connection.commit()
    con.close()

    flash("Se actualizó la calificación de " + nombre)
    return redirect(url_for("usuario"))


@app.route("/calificaciones/eliminar/<int:id>", methods=["POST"])
def eliminar_calificacion(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = request.form.get("txtNombre", "")
    con = mysql.connection.cursor()
    con.execute("DELETE FROM examen2doparcial.tb_calificaciones WHERE id=%s", (id,))
    mysql.connection.commit()
    con.close()

    flash("Se eliminó la calificación de " + nombre)
    return redirect(url_for("usuario"))


#Ruta para cerrar sesión
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/eliminar/<int:id>", methods=["POST"])
def eliminar_usuario(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol", "").lower() not in ["administrador", "admin"]:
        return "Acceso denegado", 403

    
    if id == session["id_usuario"]:
        flash("No puedes eliminar tu propia cuenta")
        return redirect(url_for("admin"))

    con = mysql.connection.cursor()
    con.execute("DELETE FROM usuarios WHERE id = %s", (id,))
    mysql.connection.commit()
    con.close()

    flash("El usuario fue eliminado correctamente")
    return redirect(url_for("admin"))


#Ruta para editar contraseña desde el panel de administrador
@app.route("/editar_password/<int:id>", methods=["POST"])
def editar_password(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol", "").lower() not in ["administrador", "admin"]:
        return "Acceso denegado", 403

    nueva_password = request.form["password_hash"]
    password_hash = generate_password_hash(nueva_password)

    con = mysql.connection.cursor()
    con.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s", (password_hash, id))
    mysql.connection.commit()
    con.close()

    flash("Contraseña actualizada correctamente")
    return redirect(url_for("admin"))



@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password"]
        confirmar_password = request.form["confirmar_password"]

        if password != confirmar_password:
            return render_template("recuperar.html", error="Las contraseñas no coinciden")

        con = mysql.connection.cursor()
        con.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))
        usuario = con.fetchone()

        if not usuario:
            con.close()
            return render_template("recuperar.html", error="No existe ninguna cuenta con ese correo")

        password_hash = generate_password_hash(password)
        con.execute(
            "UPDATE usuarios SET password_hash = %s WHERE correo = %s",
            (password_hash, correo)
        )
        mysql.connection.commit()
        con.close()

        flash("Contraseña actualizada correctamente. Ya puedes iniciar sesión.")
        return redirect(url_for("login"))

    return render_template("recuperar.html")


if __name__ == '__main__':
    app.run(port=5000, debug=True)
