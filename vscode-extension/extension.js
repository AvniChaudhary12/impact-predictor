const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

function activate(context) {
  const output = vscode.window.createOutputChannel("Impact Predictor");

  const command = vscode.commands.registerCommand("impact.rank", async () => {
    const oldDir = await vscode.window.showInputBox({ prompt: "Old code folder", value: "old_code" });
    if (!oldDir) return;
    const newDir = await vscode.window.showInputBox({ prompt: "New code folder", value: "new_code" });
    if (!newDir) return;

    const root = path.dirname(context.extensionPath);
    const python = process.platform === "win32"
      ? path.join(root, "venv", "Scripts", "python.exe")
      : path.join(root, "venv", "bin", "python");

    output.clear();
    output.show();
    output.appendLine("Analysing...");
    execFile(python, ["rank.py", oldDir, newDir], { cwd: root }, (error, stdout, stderr) => {
      output.appendLine(stdout);
      if (error) output.appendLine(stderr || error.message);
    });
  });

  context.subscriptions.push(command, output);
}

module.exports = { activate };
