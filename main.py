############## ! Imports ##############
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from time import sleep
from questionary import Style, select, text
from os import system, name as OSNAME
from rich import print
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn, SpinnerColumn
from threading import Thread, Lock
import psutil

console = Console()
driver_lock = Lock()

############## ! Functions ##############

def setSelenium():
    global allNames, chromeOptions
    chromeOptions = ChromeOptions()
    chromeOptions.add_experimental_option("detach", True)
    
    # Media stream settings
    chromeOptions.add_argument("--use-fake-ui-for-media-stream")
    chromeOptions.add_argument("--use-fake-device-for-media-stream")
    
    # Performance optimizations for 100 bots
    chromeOptions.add_argument("--disable-gpu")
    chromeOptions.add_argument("--disable-dev-shm-usage")
    chromeOptions.add_argument("--no-sandbox")
    chromeOptions.add_argument("--disable-extensions")
    chromeOptions.add_argument("--disable-software-rasterizer")
    chromeOptions.add_argument("--disable-blink-features=AutomationControlled")
    chromeOptions.add_argument("--mute-audio")  # Mute audio to save resources
    
    # Reduce memory usage
    prefs = {
        "profile.managed_default_content_settings.images": 2,  # Disable images
        "profile.default_content_setting_values.notifications": 2,  # Disable notifications
    }
    chromeOptions.add_experimental_option("prefs", prefs)
    
    # Optional: Run headless to save resources (comment out if you want to see browsers)
    # chromeOptions.add_argument("--headless")
    
    # Set window size smaller to save GPU resources
    chromeOptions.add_argument("--window-size=400,300")

    try:
        with open("names.txt") as f:
            allNames = [line.strip() for line in f.readlines() if line.strip()]
    except FileNotFoundError:
        print("[red]Error: 'names.txt' not found! Generating 100 default names...[/red]")
        allNames = [f"Bot_{i+1}" for i in range(100)]

def check_system_resources():
    """Check if system has enough resources for 100 bots"""
    mem = psutil.virtual_memory()
    cpu_count = psutil.cpu_count()
    
    print(f"\n[cyan]System Resources:[/cyan]")
    print(f"  RAM Available: {mem.available / (1024**3):.1f} GB / {mem.total / (1024**3):.1f} GB")
    print(f"  CPU Cores: {cpu_count}")
    
    # Each Chrome instance uses ~150-200MB RAM
    estimated_ram = len(allNames) * 0.2  # GB
    print(f"  Estimated RAM needed: ~{estimated_ram:.1f} GB for {len(allNames)} bots")
    
    if mem.available / (1024**3) < estimated_ram:
        print("[yellow]⚠ Warning: Low RAM! Consider reducing bot count or enabling headless mode.[/yellow]")
    
    return mem.available / (1024**3) > estimated_ram * 0.5

def wait_and_close(drivers, minutes):
    seconds = minutes * 60
    total_bots = len(drivers)
    print(f"\n[bold green]✓ All {total_bots} bots joined successfully![/bold green]")
    print(f"[bold yellow]Staying in meeting for {minutes} minutes...[/bold yellow]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("Remaining: [bold cyan]{task.fields[remaining]}[/bold cyan]")
    ) as progress:
        task = progress.add_task(f"[cyan]Session Active ({total_bots} bots)", total=seconds, remaining=f"{minutes}m 0s")
        
        for i in range(seconds):
            sleep(1)
            remaining_secs = seconds - (i + 1)
            mins = remaining_secs // 60
            secs = remaining_secs % 60
            progress.update(task, advance=1, remaining=f"{mins}m {secs}s")
    
    print("\n[yellow]Session complete. Closing all bots...[/yellow]")
    for idx, driver in enumerate(drivers):
        try:
            driver.quit()
            if (idx + 1) % 10 == 0:
                print(f"  Closed {idx + 1}/{total_bots} bots...")
        except:
            pass
    print("[green]All bots closed successfully![/green]")

def safe_switch_to_iframe(driver, timeout=10):
    try:
        WebDriverWait(driver, timeout).until(
            EC.frame_to_be_available_and_switch_to_it((By.CSS_SELECTOR, "iframe"))
        )
        return True
    except TimeoutException:
        driver.switch_to.default_content()
        return False

def handle_join_flow(driver, name, password=None):
    """Common logic for both ID and Link methods to handle Mic/Cam/Join"""
    sleep(2)
    if not safe_switch_to_iframe(driver):
        print(f"[yellow]Warning: Could not switch to iframe for {name}[/yellow]")

    # 1. Handle Password if present
    if password:
        try:
            pwd = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.ID, "input-for-pwd"))
            )
            pwd.send_keys(password)
            sleep(0.5)
        except:
            pass

    # 2. Enter Name
    try:
        user_input = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.ID, "input-for-name"))
        )
        user_input.clear()
        user_input.send_keys(name)
    except Exception as e:
        print(f"[red]Could not enter name for {name}: {e}[/red]")
        return False

    # 3. Turn ON Microphone & Camera
    try:
        audio_btn = driver.find_element(By.ID, "preview-audio-control-button")
        audio_btn.click() 
        sleep(0.3)

        video_btn = driver.find_element(By.ID, "preview-video-control-button")
        video_btn.click()
        sleep(0.3)
    except Exception as e:
        print(f"[yellow]Warning: Could not toggle media for {name}[/yellow]")

    # 4. Final Join
    try:
        user_input.send_keys(Keys.RETURN)
        sleep(1)
        return True
    except:
        try:
            driver.find_element(By.CLASS_NAME, "preview-join-button").click()
            sleep(1)
            return True
        except:
            return False

def join_bot_worker(name, url, password, drivers_list, success_count, failed_count):
    """Worker function to join a single bot"""
    driver = None
    try:
        driver = webdriver.Chrome(options=chromeOptions)
        
        driver.get(url)
        
        # If using link method, bypass prompt
        if "#success" in url:
            sleep(3)
            try:
                driver.execute_script("document.getElementsByClassName('mbTuDeF1')[0].click();")
                sleep(0.5)
                driver.execute_script("document.getElementsByTagName('a')[6].click();")
                sleep(0.5)
            except:
                pass
        
        if handle_join_flow(driver, name, password):
            with driver_lock:
                drivers_list.append(driver)
                success_count[0] += 1
            print(f"[bold green]✓[/bold green] {name} joined successfully [{success_count[0]} total]")
        else:
            with driver_lock:
                failed_count[0] += 1
            print(f"[red]✗[/red] {name} failed to join")
            if driver:
                driver.quit()
                
    except Exception as e:
        with driver_lock:
            failed_count[0] += 1
        print(f"[red]Error with {name}: {str(e)[:50]}[/red]")
        if driver:
            try:
                driver.quit()
            except:
                pass

def join_bots_parallel(names, url, password, batch_size=10):
    """Join bots in parallel batches"""
    active_drivers = []
    success_count = [0]
    failed_count = [0]
    total_bots = len(names)
    
    print(f"\n[bold cyan]Starting to join {total_bots} bots in batches of {batch_size}...[/bold cyan]\n")
    
    # Process names in batches
    for i in range(0, len(names), batch_size):
        batch = names[i:i+batch_size]
        threads = []
        batch_num = i // batch_size + 1
        total_batches = (len(names) + batch_size - 1) // batch_size
        
        print(f"[cyan]━━━ Batch {batch_num}/{total_batches} ({len(batch)} bots) ━━━[/cyan]")
        
        # Start threads for this batch
        for name in batch:
            thread = Thread(
                target=join_bot_worker,
                args=(name, url, password, active_drivers, success_count, failed_count)
            )
            thread.daemon = True
            thread.start()
            threads.append(thread)
            sleep(0.2)  # Small stagger to avoid overwhelming system
        
        # Wait for all threads in this batch to complete
        for thread in threads:
            thread.join()
        
        print(f"[green]Batch {batch_num} complete! Success: {success_count[0]}, Failed: {failed_count[0]}[/green]\n")
        sleep(1)  # Pause between batches
    
    print(f"\n[bold]Final Results:[/bold]")
    print(f"  [green]✓ Successfully joined: {success_count[0]}/{total_bots}[/green]")
    print(f"  [red]✗ Failed: {failed_count[0]}/{total_bots}[/red]")
    
    return active_drivers

def idPass():
    meeting_id = text("Enter Zoom Meeting ID:").ask().replace(' ', '')
    pwd = text("Enter Zoom Meeting Password (leave blank if none):").ask()
    batch_size = int(text("Bots per batch (recommended: 10 for 100 bots):", default="10").ask())
    wait_time = int(text("Minutes to stay in meeting:", default="30").ask())
    
    url = f"https://zoom.us/wc/{meeting_id}/join"
    active_drivers = join_bots_parallel(allNames, url, pwd if pwd else None, batch_size)
    
    if active_drivers:
        wait_and_close(active_drivers, wait_time)
    else:
        print("[red]No bots successfully joined![/red]")

def link_method():
    url = text("Enter Zoom Meeting Link:").ask()
    if "#success" not in url:
        url += "#success"
    batch_size = int(text("Bots per batch (recommended: 10 for 100 bots):", default="10").ask())
    wait_time = int(text("Minutes to stay in meeting:", default="30").ask())
    
    active_drivers = join_bots_parallel(allNames, url, None, batch_size)
    
    if active_drivers:
        wait_and_close(active_drivers, wait_time)
    else:
        print("[red]No bots successfully joined![/red]")

############## ! Main Entry Point ##############
if __name__ == "__main__":
    setSelenium()
    system("clear" if OSNAME == 'posix' else "cls")
    
    console.print(Panel.fit(
        "[bold cyan]Zoom Joiner - Mass Bot Mode[/bold cyan]\n"
        "[yellow]Optimized for 100+ bots with Mic/Cam[/yellow]",
        padding=(1, 10)
    ))
    
    print(f"\n[cyan]Loaded {len(allNames)} bot names from names.txt[/cyan]")
    
    if not check_system_resources():
        cont = text("Continue anyway? (y/n):", default="n").ask()
        if cont.lower() != 'y':
            print("[yellow]Exiting...[/yellow]")
            exit()
    
    choice = select("Join Method:", ["ID/Pass", "Link"]).ask()

    if choice == "ID/Pass":
        idPass()
    else:
        link_method()