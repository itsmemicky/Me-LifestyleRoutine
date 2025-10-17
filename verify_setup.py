#!/usr/bin/env python3
"""
Me+ Lifestyle Routine - Setup Verification Script
Run this script to verify your project setup is correct
"""

import os
import sys


def check_file(path, name):
    """Check if a file exists"""
    if os.path.exists(path):
        print(f"✅ {name}: Found")
        return True
    else:
        print(f"❌ {name}: NOT FOUND at {path}")
        return False


def check_folder(path, name):
    """Check if a folder exists"""
    if os.path.isdir(path):
        print(f"✅ {name}: Exists")
        return True
    else:
        print(f"❌ {name}: NOT FOUND at {path}")
        return False


def main():
    print("=" * 60)
    print("Me+ Lifestyle Routine - Setup Verification")
    print("=" * 60)
    print()

    all_good = True

    # Check main Python files
    print("📄 Checking Python Files...")
    all_good &= check_file("app.py", "Main Application")
    all_good &= check_file("dbConnection.py", "Database Connection")
    all_good &= check_file("category.py", "Category Module")
    all_good &= check_file("task.py", "Task Module")
    all_good &= check_file("user.py", "User Module")
    print()

    # Check folder structure
    print("📁 Checking Folder Structure...")
    all_good &= check_folder("static", "Static Folder")
    all_good &= check_folder("static/css", "CSS Folder")
    all_good &= check_folder("static/images", "Images Folder")
    all_good &= check_folder("templates", "Templates Folder")
    print()

    # Check CSS file
    print("🎨 Checking CSS Files...")
    all_good &= check_file("static/css/style.css", "Main Stylesheet")
    print()

    # Check CRITICAL logo file
    print("🖼️  Checking Logo File (CRITICAL!)...")
    logo_found = check_file("static/images/meplus-logo.jpg", "Me+ Logo")
    if logo_found:
        # Check file size
        size = os.path.getsize("static/images/meplus-logo.jpg")
        print(f"   Logo file size: {size} bytes")
        if size == 0:
            print("   ⚠️  WARNING: Logo file is empty!")
            all_good = False
        elif size < 1000:
            print("   ⚠️  WARNING: Logo file seems too small (might be corrupted)")
    else:
        all_good = False
    print()

    # Check template files
    print("📝 Checking Template Files...")
    templates = [
        "base.html",
        "index.html",
        "login.html",
        "register.html",
        "categories.html",
        "add_category.html",
        "tasks.html",
        "add_task.html",
        "planner.html",
        "calendar.html"
    ]

    for template in templates:
        path = os.path.join("templates", template)
        all_good &= check_file(path, template)
    print()

    # Check if logo is referenced correctly in templates
    print("🔍 Checking Logo References in Templates...")
    logo_refs_correct = True

    # Check base.html
    if os.path.exists("templates/base.html"):
        with open("templates/base.html", "r", encoding="utf-8") as f:
            content = f.read()
            if "images/meplus-logo.jpg" in content:
                print("✅ base.html: Logo path correct")
            else:
                print("❌ base.html: Logo path INCORRECT (should be 'images/meplus-logo.jpg')")
                logo_refs_correct = False

    # Check index.html
    if os.path.exists("templates/index.html"):
        with open("templates/index.html", "r", encoding="utf-8") as f:
            content = f.read()
            if "images/meplus-logo.jpg" in content:
                print("✅ index.html: Logo path correct")
            else:
                print("❌ index.html: Logo path INCORRECT (should be 'images/meplus-logo.jpg')")
                logo_refs_correct = False

    all_good &= logo_refs_correct
    print()

    # Final verdict
    print("=" * 60)
    if all_good:
        print("✅ ALL CHECKS PASSED! Your setup is correct!")
        print()
        print("Next steps:")
        print("1. Make sure MySQL is running")
        print("2. Create the database (run the SQL script)")
        print("3. Update database password in app.py")
        print("4. Run: python app.py")
        print("5. Open: http://127.0.0.1:5000")
    else:
        print("❌ SETUP INCOMPLETE! Please fix the issues above.")
        print()
        print("Common fixes:")
        print("1. Create missing folders: mkdir static/images")
        print("2. Copy your logo to: static/images/meplus-logo.jpg")
        print("3. Ensure logo filename is EXACTLY: meplus-logo.jpg")
    print("=" * 60)

    return 0 if all_good else 1


if __name__ == "__main__":
    sys.exit(main())