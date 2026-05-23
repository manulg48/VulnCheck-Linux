import paramiko

class Host:
    def __init__(self, ip, user, password=None, key_path=None, passphrase=None):
        self.ip = ip
        self.user = user
        self.password = password
        self.key_path = key_path
        self.passphrase = passphrase
        self.client = None

    def conectar(self):
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.client.connect(
            self.ip,
            username=self.user,
            password=self.password,
            key_filename=self.key_path,
            passphrase=self.passphrase,
        )

    def ejecutar_comando(self, comando):
        if not self.client: self.conectar()

        #get_pty=True permite que sudo acepte la entrada
        stdin, stdout, stderr = self.client.exec_command(comando, get_pty=True)

        if "sudo " in comando and self.password:
            stdin.write(self.password + '\n')
            stdin.flush()

        return stdout.read().decode(), stderr.read().decode()

    def cerrar(self):
        if self.client: self.client.close()
