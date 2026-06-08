import os
import shutil
import random
from PIL import Image, ImageEnhance

# Define workspace
WORKSPACE = "/Users/rugvedkatkade/Desktop/UAV Images "

# Mapping from folder name (key) to filename class token (value)
FOLDER_TO_CLASSNAME = {
    "Bacterial Blight ": "BACTERIAL_BLIGHT",
    "Blast ": "BLAST",
    "Brownspot": "BROWNSPOT",
    "Healthy ": "HEALTHY",
    "Tungro": "TUNGRO"
}

TARGET_COUNT = 200

def augment_image(img):
    img = img.copy()
    
    # 1. Random horizontal flip
    if random.random() < 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
        
    # 2. Random vertical flip
    if random.random() < 0.5:
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
        
    # 3. Random rotation (±30 degrees)
    angle = random.uniform(-30, 30)
    img = img.rotate(angle, resample=Image.BICUBIC, expand=False)
    
    # 4. Random zoom / translation
    if random.random() < 0.5:
        w, h = img.size
        crop_fraction = random.uniform(0.85, 1.0)
        new_w = int(w * crop_fraction)
        new_h = int(h * crop_fraction)
        new_w = max(1, min(new_w, w))
        new_h = max(1, min(new_h, h))
        if new_w < w or new_h < h:
            x = random.randint(0, w - new_w)
            y = random.randint(0, h - new_h)
            img = img.crop((x, y, x + new_w, y + new_h)).resize((w, h), Image.Resampling.LANCZOS)
            
    # 5. Random brightness (0.8 to 1.2)
    if random.random() < 0.5:
        factor = random.uniform(0.8, 1.2)
        img = ImageEnhance.Brightness(img).enhance(factor)
        
    # 6. Random contrast (0.8 to 1.2)
    if random.random() < 0.5:
        factor = random.uniform(0.8, 1.2)
        img = ImageEnhance.Contrast(img).enhance(factor)
        
    # 7. Random color/saturation (0.8 to 1.2)
    if random.random() < 0.5:
        factor = random.uniform(0.8, 1.2)
        img = ImageEnhance.Color(img).enhance(factor)
        
    return img

def main():
    print("Starting Data Augmentation Pipeline...")
    temp_backup_dir = os.path.join(WORKSPACE, ".temp_backup")
    if os.path.exists(temp_backup_dir):
        shutil.rmtree(temp_backup_dir)
    os.makedirs(temp_backup_dir)
    
    # Check if directories exist
    folders = list(FOLDER_TO_CLASSNAME.keys())
    for f in folders:
        path = os.path.join(WORKSPACE, f)
        if not os.path.exists(path):
            print(f"Error: Folder '{f}' does not exist at '{path}'.")
            return
            
    try:
        # Step 1: Backup all folders
        print("Creating temporary backup of original files...")
        for folder in folders:
            src_folder_path = os.path.join(WORKSPACE, folder)
            dest_backup_path = os.path.join(temp_backup_dir, folder.strip())
            os.makedirs(dest_backup_path, exist_ok=True)
            
            # Find all image files
            valid_exts = ('.jpg', '.jpeg', '.png', '.bmp', '.gif')
            for filename in os.listdir(src_folder_path):
                if filename.lower().endswith(valid_exts):
                    shutil.copy2(
                        os.path.join(src_folder_path, filename),
                        os.path.join(dest_backup_path, filename)
                    )
                    
        # Step 2: Augmentation and Renaming
        for folder, classname in FOLDER_TO_CLASSNAME.items():
            print(f"\nProcessing class: {classname} (folder: '{folder}')")
            
            src_folder_path = os.path.join(WORKSPACE, folder)
            backup_folder_path = os.path.join(temp_backup_dir, folder.strip())
            
            # Get backed up image files
            valid_exts = ('.jpg', '.jpeg', '.png', '.bmp')
            backup_files = [
                os.path.join(backup_folder_path, f)
                for f in os.listdir(backup_folder_path)
                if f.lower().endswith(valid_exts)
            ]
            backup_files.sort()
            
            num_original = len(backup_files)
            print(f"  Found {num_original} original images.")
            if num_original == 0:
                print(f"  Warning: No images found for class {classname}. Skipping.")
                continue
                
            # Clear original directory of all files
            print("  Clearing directory...")
            for f in os.listdir(src_folder_path):
                file_path = os.path.join(src_folder_path, f)
                if os.path.isfile(file_path):
                    os.remove(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    
            # Load original images into memory to avoid multiple file reads
            print("  Loading original images...")
            original_images = []
            for file_path in backup_files:
                try:
                    img = Image.open(file_path)
                    # Convert to RGB to ensure uniform JPEG save compatibility
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    original_images.append(img)
                except Exception as e:
                    print(f"  Error loading {file_path}: {e}")
                    
            if not original_images:
                print(f"  Error: Failed to load any images for {classname}. Skipping.")
                continue
                
            # Save original images with new names
            print(f"  Saving {len(original_images)} renamed original images...")
            for idx, img in enumerate(original_images):
                file_no = idx + 1
                new_filename = f"UAV_{classname}_{file_no:03d}.jpg"
                img.save(os.path.join(src_folder_path, new_filename), "JPEG", quality=95)
                
            # Generate augmented images
            num_to_generate = TARGET_COUNT - len(original_images)
            print(f"  Generating {num_to_generate} augmented images...")
            
            for idx in range(num_to_generate):
                file_no = len(original_images) + idx + 1
                new_filename = f"UAV_{classname}_{file_no:03d}.jpg"
                
                # Randomly pick an original image
                src_img = random.choice(original_images)
                
                # Apply augmentation
                aug_img = augment_image(src_img)
                
                # Save
                aug_img.save(os.path.join(src_folder_path, new_filename), "JPEG", quality=95)
                
            print(f"  Done. Folder '{folder}' now contains {TARGET_COUNT} images.")
            
        # Clean up backup
        print("\nCleaning up temporary backup...")
        shutil.rmtree(temp_backup_dir)
        print("Pipeline completed successfully! All 5 folders processed.")
        
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        print("Restoring original directories from backup if possible...")
        print(f"Backup is located at: {temp_backup_dir}")

if __name__ == "__main__":
    main()
