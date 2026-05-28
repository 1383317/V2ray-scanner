# 🛰️ V2Ray Config Scanner

A high-performance, multi-threaded Python GUI application for scanning, testing, and sorting V2Ray/Xray configurations (Vmess, Vless, Trojan, Shadowsocks). 

Unlike standard scanners that only perform a simple TCP ping, this tool uses **Xray-core** in the background to measure the **Real Delay** of the connections, ensuring you get the most accurate and reliable configs.

## ✨ Features
* **Multi-threaded TCP Ping:** Blazing fast initial scan using up to 100 concurrent threads.
* **Real Delay Measurement:** Tests actual connection speed and routing delay using `xray.exe`.
* **Multiple Sub Support:** Automatically reads and merges links from multiple subscription files (`sub*.txt`) simultaneously.
* **Modern GUI:** Built with `CustomTkinter` for a sleek, dark-mode user interface.
* **Smart Sorting:** Automatically filters dead configs and outputs the top 21 fastest servers into a neat `21.txt` file.
* **One-Click Copy:** Easily copy the best configs directly from the UI to your clipboard.

## 🛠️ Prerequisites
Before running the scanner, ensure you have the following installed:
1. **Python 3.8+**
2. Required Python libraries:
   ```bash
   pip install customtkinter requests
3. Xray-core: You must download the Windows 64-bit executable of Xray-core and place the xray.exe file directly in the same directory as scanner.py.
🚀 *How to Use*:
     1. Create one or more text files containing your VPN configs (e.g., vmess://, vless://).
       Important: Name your text files starting with sub (e.g., sub1.txt, sub-premium.txt).
     2. Run the application:
       cmd --> python scanner.py
     3. Click "Select Folder with Files" and choose the directory containing your sub*.txt files.
     4. Click "Start Scanning".
        Tip: You can click "Skip TCP & Proceed" at any time to halt the initial scan and immediately test the real delay of the currently passed configs.
     5. Once finished, click "Copy Top 21 Configs" or find the generated 21.txt file in your selected folder.
  
        
⚠️ *Disclaimer:*
This tool is for educational and network testing purposes only.


xray core : [https://github.com/XTLS/Xray-core](url)
