from pathlib import Path
from queue import Queue
import threading
import time
from PIL import Image
import filters


INPUT_DIR = Path("InputImages")
OUTPUT_DIR = Path("OutputImages")

OUTPUT_SUBDIRS = {
    "invert": OUTPUT_DIR / "Inversed",
    "gray": OUTPUT_DIR / "BlackAndWhite",
    "blur": OUTPUT_DIR / "Blured",
}

FILTER_NAMES = ["invert", "gray", "blur"]

SUFFIX_MAP = {
    "invert": "invert",
    "gray": "gray",
    "blur": "blur",
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

NUM_WORKERS = 3

LOG_RECORDS = []
LOG_LOCK = threading.Lock()
GLOBAL_START_TIME = 0.

def get_filter_by_name(name: str):
    if name == "invert":
        return filters.invert_image
    elif name == "gray":
        return filters.grayscale_image
    elif name == "blur":
        return filters.blur_image


def process_one_file(input_path: Path) -> None:
    thread_name = threading.current_thread().name
    img = Image.open(input_path)
    start = time.time()
    
    for filter_name in FILTER_NAMES:
        filter_fn = get_filter_by_name(filter_name)
        result_img = filter_fn(img)

        output_subdir = OUTPUT_SUBDIRS[filter_name]
        output_subdir.mkdir(parents=True, exist_ok=True)

        suffix = SUFFIX_MAP[filter_name]
        output_filename = f"{input_path.stem}_{suffix}{input_path.suffix}"
        output_path = output_subdir / output_filename

        result_img.save(output_path)

    end = time.time()
    
    log_record = {
        "input": str(input_path),
        "thread": thread_name,
        "start": start - GLOBAL_START_TIME,
        "end": end - GLOBAL_START_TIME,
        "output": "successful",
    }
    
    with LOG_LOCK:
        LOG_RECORDS.append(log_record)

def one_thread_tasks(task_queue: Queue) -> None:
    while True:
        input_path = task_queue.get()

        if input_path is None:
            task_queue.task_done()
            break

        process_one_file(input_path)
        task_queue.task_done()

def main():
    global GLOBAL_START_TIME
    
    OUTPUT_DIR.mkdir(parents = True, exist_ok = True)
    task_queue = Queue()

    threads = []
    for i in range(NUM_WORKERS):
        t = threading.Thread(target = one_thread_tasks, args = (task_queue,), name = f"Thread-{i + 1}")
        t.start()
        threads.append(t)

    GLOBAL_START_TIME = time.time()
    tasks_count = 0
    for x in INPUT_DIR.iterdir():
        if not x.is_file():
            continue
        if x.suffix.lower() not in IMAGE_EXTS:
            continue
        task_queue.put(x)
        tasks_count += 1

    if tasks_count == 0:
        print("Нет входных изображений для обработки.")
        for i in range(NUM_WORKERS):
            task_queue.put(None)
        task_queue.join()
        for t in threads:
            t.join()
        return

    print(f"Найдено файлов для обработки: {tasks_count}")
    print(f"Запущено потоков: {NUM_WORKERS}")

    for i in range(NUM_WORKERS):
        task_queue.put(None)

    task_queue.join()

    for t in threads:
        t.join()

    print("Обработка всех файлов завершена.")

    log_path = OUTPUT_DIR / "processing_log.txt"
    sorted_records = sorted(LOG_RECORDS, key = lambda x: x["start"])
    
    with log_path.open("w", encoding="utf-8") as f:
        thread_counts = {}
        for rec in sorted_records:
            thread_name = rec["thread"]
            if thread_name in thread_counts:
                thread_counts[thread_name] += 1
            else:
                thread_counts[thread_name] = 1
                
        f.write("Total files processed by thread:\n")    
        for thread_name in sorted(thread_counts.keys()):
            count = thread_counts[thread_name]
            f.write(f"{thread_name}: {count}\n")
        f.write("\n\n")
        
        f.write("Every operation:\n")
        for rec in sorted_records:
            f.write(f"input: {rec['input']}\n")
            f.write(f"thread: {rec['thread']}\n")
            f.write(f"start: {rec['start']:.6f}\n")
            f.write(f"end: {rec['end']:.6f}\n")
            f.write(f"output: {rec['output']}\n")
            f.write("\n")
    
if __name__ == "__main__":
    main()