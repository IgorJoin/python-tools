"""
Wraps the behavior of the libs wexpect (Windows) and pexpect (Unix), making it easy
to call terminal functions without worrying about the OS being used.

based on https://github.com/stack-spot/stacklifecycle-oscli/blob/main/oscli/integration/spawn.py
"""
import os
import re
import sys
from time import sleep

from lib.corelib.string import string_contains_all
from lib.corelib.string import string_not_contains_all

COMMAND_DEFAULT_TIMEOUT = 120  # seconds

MACOS = "macos"
WINDOWS = "windows"
LINUX = "linux"

if "darwin" in sys.platform:
    CURRENT_OS = MACOS
    import pexpect as terminal
elif "linux" in sys.platform:
    CURRENT_OS = LINUX
    import pexpect as terminal
elif "win32" in sys.platform:
    CURRENT_OS = WINDOWS
    import wexpect as terminal
else:
    CURRENT_OS = "unknown:" + sys.platform
    import pexpect as terminal

EOF_EXCEPTION = terminal.EOF

if CURRENT_OS == WINDOWS:
    KEY_UP = '\x1b[A'
    KEY_DOWN = '\x1b[B'
    KEY_ESC = '\x1b'  # TODO: test
    TIMEOUT_EXCEPTION = terminal.wexpect_util.TIMEOUT
else:
    KEY_UP = '\x1b[A'
    KEY_DOWN = '\x1b[B'
    KEY_ESC = '\x1b\r'
    TIMEOUT_EXCEPTION = terminal.TIMEOUT


class TerminalSpawn(terminal.spawn):
    def __init__(self, command: str, *args, **kwargs):
        print("\n####### Command: " + command, flush=True)
        if not args:
            args = []

        if 'timeout' not in kwargs:
            kwargs.setdefault('timeout', COMMAND_DEFAULT_TIMEOUT)

        kwargs.setdefault('encoding', 'utf-8')  # TODO: change encoding type according to SO?
        kwargs.setdefault('logfile', sys.stdout)

        # Work-around: If the dir is specified but doesn't exist, the lib freezes, so it's necessary to manually check
        if kwargs.get('cwd') is not None:
            _command_folder_path = kwargs.get('cwd')
            if not os.path.isdir(_command_folder_path):
                raise Exception(f"Invalid path: {_command_folder_path}")

        super().__init__(command, *args, **kwargs)

    def sendline(self, s="") -> terminal.spawn.sendline:
        sendline = None
        if CURRENT_OS == WINDOWS:
            if s == "":
                sendline = super().sendline()
            else:
                self.send(s)
                sleep(0.1)
                sendline = super().sendline()
            sleep(0.1)
        else:
            sendline = super().sendline(s)

        return sendline

    def send(self, s="") -> terminal.spawn.send:
        return super().send(s)

    def expect(self, s="") -> terminal.spawn.expect:
        return super().expect(s)

    def wait(self) -> terminal.spawn.wait:
        return super().wait()

    def read(self) -> str:
        if CURRENT_OS == WINDOWS:
            return super().read()
        return super().read().decode("utf-8")

    def readline(self) -> terminal.spawn.read:
        return super().readline()

    def readlines(self) -> terminal.spawn.readlines:
        return super().readlines()

    def close(self) -> terminal.spawn.close:
        try:
            return super().close()
        finally:
            if CURRENT_OS == WINDOWS:
                super().wait()

    def expect_none(self, output, timeout=2):
        output_showing = False
        try:
            super().expect(output, timeout=timeout)
            output_showing = True
        except TIMEOUT_EXCEPTION:
            print("", flush=True)

        if output_showing:
            raise Exception(f"Value '{output}' found!")

    def answer_prompt(self, prompt_text, response_text=''):
        if not prompt_text:
            raise Exception("Argument prompt_text should not be empty")
        self.expect(prompt_text)
        self.sendline(response_text)


# https://stackoverflow.com/a/38662876
def escape_ansi(line):
    ansi_escape = re.compile(r'(?:\x1b[@-_]|[\x80-\x9F])[0-?]*[ -/]*[@-~]')
    return ansi_escape.sub('', line)


def __execute_command(command, cwd=None, timeout=COMMAND_DEFAULT_TIMEOUT, print_output=True):
    if cwd is not None and not os.path.isdir(cwd):
        raise Exception(f"Invalid path: {cwd}")

    all_output = ""
    child_process = TerminalSpawn(command, cwd=cwd, timeout=timeout)

    # Comment this when debugging in PyCham IDE: https://youtrack.jetbrains.com/issue/PY-47608/PyCharm-debugger-failing-to-debug-pytest-testcase-using-pxssh-if-logfilesys.stdout
    # child_process.logfile_read = sys.stdout

    child_process.expect(EOF_EXCEPTION)
    all_output = child_process.before
    child_process.close()
    return child_process.exitstatus, all_output


def execute_command(command, cwd=None, timeout=COMMAND_DEFAULT_TIMEOUT, raise_exception_on_error=True,
                    print_output=True):
    command_tuple = __execute_command(command, cwd, timeout, print_output)
    exit_code = command_tuple[0]
    command_output = command_tuple[1]
    if raise_exception_on_error:
        if exit_code != 0:
            raise Exception(f"Command \n {command} \n exited with code {exit_code}!")

    return exit_code, command_output


# Executes a command and checks if the output contains all the values of string_list
def command_output_contains_all(command, cwd=None, timeout=COMMAND_DEFAULT_TIMEOUT, expected_output=[]):
    if not isinstance(expected_output, list):
        raise Exception("Argument should be a list")
    command_output = execute_command(command=command, cwd=cwd, timeout=timeout, raise_exception_on_error=False)[1]
    return string_contains_all(command_output, expected_output)


# Executes a command and checks if the output does not contain all the values of string_list
def command_output_not_contains_all(command, cwd=None, timeout=COMMAND_DEFAULT_TIMEOUT, expected_output=[]):
    if not isinstance(expected_output, list):
        raise Exception("Argument should be a list")
    command_output = execute_command(command=command, cwd=cwd, timeout=timeout, raise_exception_on_error=False)[1]
    return string_not_contains_all(command_output, expected_output)


def command_error_output_contains(command, cwd=None, timeout=COMMAND_DEFAULT_TIMEOUT, expected_error_output=[]):
    if not isinstance(expected_error_output, list):
        raise Exception("Argument should be a list")
    child_process = TerminalSpawn(command, cwd=cwd, timeout=timeout)
    child_process.expect(EOF_EXCEPTION)
    command_output = str(child_process.before)
    child_process.close()
    if child_process.exitstatus == 0:
        raise Exception(f"Command \n {command} \n exited with code 0. The command was expected to fail!")
    return string_contains_all(command_output, expected_error_output)
