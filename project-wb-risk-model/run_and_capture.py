import os
import subprocess
import glob

def main():
    scripts = sorted(glob.glob("scripts/diagnose_*.py"))
    output_file = "diagnostic_outputs.md"
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("# Diagnostic Scripts Output\n\n")
        
        for script in scripts:
            print(f"Running {script}...")
            f.write(f"## {script}\n\n")
            f.write("```text\n")
            
            try:
                result = subprocess.run(["python", script], capture_output=True, text=True, check=False)
                f.write(result.stdout)
                if result.stderr:
                    f.write("\n--- STDERR ---\n")
                    f.write(result.stderr)
            except Exception as e:
                f.write(f"Error running script: {e}\n")
            
            f.write("```\n\n")
    
    print(f"All scripts completed. Output saved to {output_file}")

if __name__ == "__main__":
    main()
