def execute_fake_command(command, username):
    command = command.strip()
    if not command:
        return ""
    if command in ("exit", "logout"):
        return None
    if command == "help":
        return "Available commands: help, ls, whoami, uname, exit"
    if command == "ls":
        return "readme.txt  logs  tmp"
    if command == "whoami":
        return username
    if command == "uname":
        return "Linux honeypot 6.1.0 x86_64 GNU/Linux"
    return f"{command.split()[0]}: command not found"


def run_fake_shell(read_line, write, username):
    write("Fake shell. Type 'help' for available commands.\r\n")
    write("honeypot$ ")
    while True:
        command = read_line()
        if command is None:
            return
        response = execute_fake_command(command, username)
        if response is None:
            write("Goodbye.\r\n")
            return
        if response:
            write(response + "\r\n")
        write("honeypot$ ")
