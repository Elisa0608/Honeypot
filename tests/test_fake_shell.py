from src.fake_shell import execute_fake_command, run_fake_shell


def test_fake_commands_return_simulated_responses():
    assert execute_fake_command("ls", "alice") == "readme.txt  logs  tmp"
    assert execute_fake_command("whoami", "alice") == "alice"
    assert execute_fake_command("uname", "alice").startswith("Linux honeypot")


def test_fake_shell_handles_help_unknown_command_and_exit():
    commands = iter(["help", "not-a-command", "exit"])
    output = []

    run_fake_shell(lambda: next(commands, None), output.append, "alice")

    text = "".join(output)
    assert "help, ls, whoami, uname, exit" in text
    assert "not-a-command: command not found" in text
    assert "Goodbye." in text


def test_fake_command_does_not_interpret_shell_syntax():
    assert execute_fake_command("whoami; uname", "alice") == (
        "whoami;: command not found"
    )
