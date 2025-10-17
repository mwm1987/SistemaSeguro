# test_node_simple.py
import subprocess

node_path = r'C:\Tools\nodejs\node-v18.20.4-win-x64\node.exe'

try:
    result = subprocess.run([node_path, '--version'], capture_output=True, text=True)
    print(f"Node.js funciona: {result.stdout.strip()}")
    
    # Probar un script simple
    test_script = "console.log('Node portable funcionando');"
    result = subprocess.run([node_path, '-e', test_script], capture_output=True, text=True)
    print(f"Script test: {result.stdout.strip()}")
    
except Exception as e:
    print(f"Error: {e}")