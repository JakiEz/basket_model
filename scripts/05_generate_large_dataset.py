"""
Generate large-scale retail dataset for basket completion model.
- 100,000 baskets -> 20,000
- ~200 products
- 10 categories (Food, Stationery, Personal Care, Household, Electronics, Pet, Baby, Automotive, Sports, Snacks & Drinks)
- Realistic Thai retail prices (THB)
"""

import os
import json
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from itertools import combinations
from collections import Counter
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

product_catalog = {
    "Food & Cooking": {
        "products": [
            ("Mama Instant Noodles", 6), ("Yum Yum Instant Noodles", 6), ("White Rice 5kg", 155),
            ("Sticky Rice 1kg", 45), ("Cooking Oil 1L", 48), ("Soy Sauce 500ml", 22),
            ("Fish Sauce 300ml", 18), ("Oyster Sauce 300ml", 25), ("Eggs (10 pack)", 42),
            ("Fresh Milk 1L", 36), ("Bread Loaf", 29), ("Butter 200g", 55),
            ("Nescafe 3in1 (10 sachets)", 69), ("Spaghetti 500g", 32), ("Tomato Sauce Heinz 300g", 39),
            ("Canned Tuna Sealect", 29), ("Coconut Milk 400ml", 22), ("Curry Paste 50g", 15),
            ("Garlic 200g", 18), ("Dried Chili 100g", 20), ("Sugar 1kg", 28),
            ("Salt 500g", 10), ("Vinegar 700ml", 19), ("Sesame Oil 200ml", 45),
        ],
        "basket_templates": [
            ["Mama Instant Noodles", "Eggs (10 pack)", "Soy Sauce 500ml"],
            ["Mama Instant Noodles", "Eggs (10 pack)", "Fish Sauce 300ml"],
            ["Mama Instant Noodles", "Eggs (10 pack)", "Soy Sauce 500ml", "Dried Chili 100g"],
            ["Mama Instant Noodles", "Eggs (10 pack)", "Fish Sauce 300ml", "Garlic 200g"],
            ["Mama Instant Noodles", "Soy Sauce 500ml"],
            ["Yum Yum Instant Noodles", "Eggs (10 pack)", "Soy Sauce 500ml"],
            ["Yum Yum Instant Noodles", "Eggs (10 pack)", "Dried Chili 100g"],
            ["White Rice 5kg", "Cooking Oil 1L", "Soy Sauce 500ml", "Fish Sauce 300ml"],
            ["White Rice 5kg", "Cooking Oil 1L", "Eggs (10 pack)", "Garlic 200g"],
            ["White Rice 5kg", "Cooking Oil 1L", "Eggs (10 pack)"],
            ["White Rice 5kg", "Cooking Oil 1L", "Soy Sauce 500ml"],
            ["White Rice 5kg", "Cooking Oil 1L", "Oyster Sauce 300ml", "Garlic 200g"],
            ["White Rice 5kg", "Coconut Milk 400ml", "Curry Paste 50g", "Fish Sauce 300ml"],
            ["White Rice 5kg", "Coconut Milk 400ml", "Curry Paste 50g"],
            ["White Rice 5kg", "Fish Sauce 300ml", "Garlic 200g", "Dried Chili 100g"],
            ["White Rice 5kg", "Canned Tuna Sealect", "Soy Sauce 500ml"],
            ["Bread Loaf", "Butter 200g", "Fresh Milk 1L"],
            ["Bread Loaf", "Butter 200g", "Fresh Milk 1L", "Eggs (10 pack)"],
            ["Bread Loaf", "Butter 200g", "Eggs (10 pack)"],
            ["Bread Loaf", "Fresh Milk 1L"],
            ["Nescafe 3in1 (10 sachets)", "Fresh Milk 1L", "Bread Loaf", "Sugar 1kg"],
            ["Nescafe 3in1 (10 sachets)", "Fresh Milk 1L", "Sugar 1kg"],
            ["Nescafe 3in1 (10 sachets)", "Fresh Milk 1L", "Bread Loaf"],
            ["Nescafe 3in1 (10 sachets)", "Sugar 1kg"],
            ["Spaghetti 500g", "Tomato Sauce Heinz 300g", "Cooking Oil 1L"],
            ["Spaghetti 500g", "Tomato Sauce Heinz 300g", "Canned Tuna Sealect"],
            ["Spaghetti 500g", "Tomato Sauce Heinz 300g"],
            ["Sticky Rice 1kg", "Curry Paste 50g", "Coconut Milk 400ml"],
            ["Sticky Rice 1kg", "Curry Paste 50g", "Fish Sauce 300ml"],
            ["Cooking Oil 1L", "Garlic 200g", "Oyster Sauce 300ml", "Soy Sauce 500ml"],
            ["Cooking Oil 1L", "Garlic 200g", "Soy Sauce 500ml"],
            ["Cooking Oil 1L", "Eggs (10 pack)", "Salt 500g"],
            ["Eggs (10 pack)", "Cooking Oil 1L", "Soy Sauce 500ml"],
            ["Sesame Oil 200ml", "Soy Sauce 500ml", "Vinegar 700ml"],
            ["Sugar 1kg", "Salt 500g", "Cooking Oil 1L"],
            ["Coconut Milk 400ml", "Curry Paste 50g", "Fish Sauce 300ml", "Garlic 200g"],
            ["Canned Tuna Sealect", "Bread Loaf"],
            ["Fish Sauce 300ml", "Soy Sauce 500ml", "Oyster Sauce 300ml"],
        ],
    },
    "Snacks & Drinks": {
        "products": [
            ("Lay's Chips 75g", 30), ("Snickers Bar", 25), ("Oishi Green Tea 500ml", 20),
            ("Coke 325ml", 14), ("Pepsi 325ml", 14), ("Sprite 325ml", 14),
            ("Drinking Water 1.5L", 10), ("Singha Soda 325ml", 12), ("M150 Energy Drink", 10),
            ("Nestle Cereal 330g", 89), ("Oreo Cookies", 25), ("Pocky Chocolate", 25),
            ("KitKat Bar", 20), ("Tasto Chips 75g", 28), ("Pretz Snack Sticks", 18),
            ("Dutch Mill Yogurt Drink", 12), ("Meji Milk Box 200ml", 14), ("Red Bull 250ml", 15),
            ("Ichitan Green Tea 500ml", 20), ("Nom Yen Pink Milk 250ml", 12),
        ],
        "basket_templates": [
            ["Lay's Chips 75g", "Coke 325ml", "Snickers Bar"],
            ["Lay's Chips 75g", "Coke 325ml"],
            ["Lay's Chips 75g", "Pepsi 325ml", "Oreo Cookies"],
            ["Lay's Chips 75g", "Pepsi 325ml"],
            ["Lay's Chips 75g", "Sprite 325ml", "KitKat Bar"],
            ["Oishi Green Tea 500ml", "Pocky Chocolate"],
            ["Oishi Green Tea 500ml", "Snickers Bar"],
            ["Oishi Green Tea 500ml", "Pretz Snack Sticks"],
            ["Coke 325ml", "Tasto Chips 75g", "KitKat Bar"],
            ["Coke 325ml", "Snickers Bar"],
            ["Coke 325ml", "Oreo Cookies", "Pocky Chocolate"],
            ["Red Bull 250ml", "M150 Energy Drink"],
            ["Red Bull 250ml", "Drinking Water 1.5L"],
            ["M150 Energy Drink", "Drinking Water 1.5L"],
            ["Drinking Water 1.5L", "Snickers Bar"],
            ["Drinking Water 1.5L", "KitKat Bar"],
            ["Nestle Cereal 330g", "Fresh Milk 1L"],
            ["Nestle Cereal 330g", "Meji Milk Box 200ml"],
            ["Dutch Mill Yogurt Drink", "Nom Yen Pink Milk 250ml"],
            ["Dutch Mill Yogurt Drink", "Meji Milk Box 200ml"],
            ["Sprite 325ml", "Pretz Snack Sticks", "Pocky Chocolate"],
            ["Ichitan Green Tea 500ml", "Oreo Cookies"],
            ["Ichitan Green Tea 500ml", "Pocky Chocolate"],
            ["Singha Soda 325ml", "Drinking Water 1.5L"],
            ["Tasto Chips 75g", "Pepsi 325ml", "Snickers Bar"],
            ["Tasto Chips 75g", "Coke 325ml"],
            ["Pocky Chocolate", "KitKat Bar", "Oreo Cookies"],
            ["Pretz Snack Sticks", "Lay's Chips 75g", "Coke 325ml"],
            ["Nom Yen Pink Milk 250ml", "Pocky Chocolate"],
            ["Meji Milk Box 200ml", "Snickers Bar"],
        ],
    },
    "Stationery & Office": {
        "products": [
            ("Pencil 2B Mongol (12 pcs)", 30), ("Quantum Ballpen (5 pcs)", 25),
            ("Notebook A4 Campap 80pg", 19), ("Double A A4 Paper 500 sheets", 99),
            ("Eraser Pack (3 pcs)", 10), ("Ruler 30cm", 12), ("Stabilo Highlighter Set (4)", 65),
            ("Post-it Sticky Notes", 35), ("Binder Clips Box", 15), ("Kangaro Stapler", 55),
            ("Staples Box (1000)", 12), ("Scissors Tombow", 35), ("Glue Stick UHU (2 pcs)", 25),
            ("Correction Tape Pentel", 19), ("Clear File Folder Pack (10)", 45),
            ("Whiteboard Marker Set (4)", 55), ("Casio Calculator FX-991", 189),
            ("Desk Organizer", 89), ("Paper Clips Box (100)", 10), ("Tape Dispenser + Tape", 29),
        ],
        "basket_templates": [
            ["Pencil 2B Mongol (12 pcs)", "Eraser Pack (3 pcs)", "Notebook A4 Campap 80pg"],
            ["Pencil 2B Mongol (12 pcs)", "Eraser Pack (3 pcs)", "Notebook A4 Campap 80pg", "Ruler 30cm"],
            ["Quantum Ballpen (5 pcs)", "Notebook A4 Campap 80pg", "Stabilo Highlighter Set (4)"],
            ["Quantum Ballpen (5 pcs)", "Notebook A4 Campap 80pg", "Correction Tape Pentel"],
            ["Double A A4 Paper 500 sheets", "Kangaro Stapler", "Staples Box (1000)"],
            ["Double A A4 Paper 500 sheets", "Clear File Folder Pack (10)", "Binder Clips Box"],
            ["Post-it Sticky Notes", "Quantum Ballpen (5 pcs)", "Stabilo Highlighter Set (4)"],
            ["Scissors Tombow", "Glue Stick UHU (2 pcs)", "Double A A4 Paper 500 sheets"],
            ["Casio Calculator FX-991", "Notebook A4 Campap 80pg", "Quantum Ballpen (5 pcs)"],
            ["Desk Organizer", "Paper Clips Box (100)", "Binder Clips Box", "Tape Dispenser + Tape"],
            ["Clear File Folder Pack (10)", "Binder Clips Box", "Paper Clips Box (100)"],
        ],
    },
    "Personal Care": {
        "products": [
            ("Pantene Shampoo 400ml", 109), ("Pantene Conditioner 400ml", 109),
            ("Dettol Body Wash 500ml", 89), ("Colgate Toothpaste 150g", 45),
            ("Colgate Toothbrush", 25), ("Lifebuoy Hand Soap 250ml", 35),
            ("Biore Facial Foam 100g", 99), ("Nivea Moisturizer 50ml", 145),
            ("Biore Sunscreen SPF50", 199), ("Nivea Deo Spray", 79),
            ("Cotton Pads Puff (80 pcs)", 29), ("Kleenex Tissue (5 pack)", 59),
            ("Dettol Wet Wipes", 29), ("Gillette Razor (3 pcs)", 65),
            ("Vaseline Lip Therapy", 39), ("Head & Shoulders Shampoo 400ml", 119),
            ("Dove Bar Soap (4 pack)", 69), ("Listerine Mouthwash 250ml", 59),
        ],
        "basket_templates": [
            ["Pantene Shampoo 400ml", "Pantene Conditioner 400ml", "Dettol Body Wash 500ml"],
            ["Pantene Shampoo 400ml", "Pantene Conditioner 400ml"],
            ["Colgate Toothpaste 150g", "Colgate Toothbrush"],
            ["Colgate Toothpaste 150g", "Colgate Toothbrush", "Listerine Mouthwash 250ml"],
            ["Biore Facial Foam 100g", "Nivea Moisturizer 50ml", "Cotton Pads Puff (80 pcs)"],
            ["Biore Facial Foam 100g", "Nivea Moisturizer 50ml", "Biore Sunscreen SPF50"],
            ["Dettol Body Wash 500ml", "Lifebuoy Hand Soap 250ml", "Nivea Deo Spray"],
            ["Kleenex Tissue (5 pack)", "Dettol Wet Wipes"],
            ["Gillette Razor (3 pcs)", "Nivea Deo Spray", "Dettol Body Wash 500ml"],
            ["Head & Shoulders Shampoo 400ml", "Dettol Body Wash 500ml"],
            ["Dove Bar Soap (4 pack)", "Lifebuoy Hand Soap 250ml"],
            ["Biore Sunscreen SPF50", "Vaseline Lip Therapy", "Nivea Moisturizer 50ml"],
        ],
    },
    "Household & Cleaning": {
        "products": [
            ("Sunlight Dish Soap 500ml", 29), ("Attack Detergent 1kg", 109),
            ("Comfort Softener 1L", 69), ("Ajax Floor Cleaner 1L", 49),
            ("Scotch-Brite Sponge (3 pcs)", 19), ("Trash Bags 30L (20 pcs)", 35),
            ("Scott Paper Towels (2 rolls)", 45), ("Scott Toilet Paper (6 rolls)", 79),
            ("Windex Glass Cleaner 500ml", 45), ("Haiter Bleach 1L", 32),
            ("Broom", 69), ("Dust Pan", 39), ("Glade Air Freshener", 55),
            ("Rubber Gloves", 25), ("Spin Mop Refill", 49),
            ("Downy Fabric Softener 1L", 75), ("Vim Bathroom Cleaner 500ml", 39),
        ],
        "basket_templates": [
            ["Sunlight Dish Soap 500ml", "Scotch-Brite Sponge (3 pcs)", "Scott Paper Towels (2 rolls)"],
            ["Sunlight Dish Soap 500ml", "Scotch-Brite Sponge (3 pcs)"],
            ["Attack Detergent 1kg", "Comfort Softener 1L"],
            ["Attack Detergent 1kg", "Comfort Softener 1L", "Haiter Bleach 1L"],
            ["Attack Detergent 1kg", "Downy Fabric Softener 1L"],
            ["Ajax Floor Cleaner 1L", "Rubber Gloves", "Spin Mop Refill"],
            ["Scott Toilet Paper (6 rolls)", "Trash Bags 30L (20 pcs)", "Glade Air Freshener"],
            ["Broom", "Dust Pan", "Ajax Floor Cleaner 1L"],
            ["Windex Glass Cleaner 500ml", "Scott Paper Towels (2 rolls)", "Rubber Gloves"],
            ["Vim Bathroom Cleaner 500ml", "Rubber Gloves", "Haiter Bleach 1L"],
        ],
    },
    "Electronics & Accessories": {
        "products": [
            ("USB-C Cable 1m", 79), ("Phone Case Silicone", 129), ("Screen Protector Film", 59),
            ("Remax Earbuds", 259), ("Anker Power Bank 10000mAh", 459),
            ("Energizer AA (4 pack)", 55), ("Energizer AAA (4 pack)", 55),
            ("Mouse Pad", 59), ("Logitech Wireless Mouse", 349),
            ("SanDisk USB 32GB", 159), ("HDMI Cable 2m", 129),
            ("Laptop Stand Adjustable", 490), ("Webcam Cover", 29),
            ("Cable Organizer Box", 79), ("LED Desk Lamp USB", 289),
            ("Phone Ring Holder", 49), ("Bluetooth Speaker Mini", 299),
        ],
        "basket_templates": [
            ["Phone Case Silicone", "Screen Protector Film"],
            ["Phone Case Silicone", "Screen Protector Film", "USB-C Cable 1m"],
            ["USB-C Cable 1m", "Anker Power Bank 10000mAh"],
            ["USB-C Cable 1m", "Anker Power Bank 10000mAh", "Cable Organizer Box"],
            ["Logitech Wireless Mouse", "Mouse Pad"],
            ["Logitech Wireless Mouse", "Mouse Pad", "LED Desk Lamp USB"],
            ["Energizer AA (4 pack)", "Energizer AAA (4 pack)"],
            ["Laptop Stand Adjustable", "LED Desk Lamp USB", "Webcam Cover"],
            ["SanDisk USB 32GB", "USB-C Cable 1m"],
            ["HDMI Cable 2m", "Cable Organizer Box"],
            ["Remax Earbuds", "Phone Case Silicone", "USB-C Cable 1m"],
            ["Phone Ring Holder", "Phone Case Silicone", "Screen Protector Film"],
            ["Bluetooth Speaker Mini", "USB-C Cable 1m"],
        ],
    },
    "Pet Supplies": {
        "products": [
            ("Dog Food Pedigree 3kg", 199), ("Cat Food Whiskas 1.2kg", 149),
            ("Dog Treats Jerky 80g", 45), ("Cat Treats Temptations 75g", 49),
            ("Pet Shampoo 250ml", 89), ("Dog Leash Nylon", 99),
            ("Cat Litter 5L", 119), ("Pet Bowl Stainless Steel", 59),
            ("Dog Toy Rubber Ball", 39), ("Cat Toy Feather Stick", 35),
            ("Flea Collar Dog", 129), ("Flea Collar Cat", 99),
            ("Pet Waste Bags (50 pcs)", 29), ("Cat Scratching Pad", 79),
            ("Dog Nail Clipper", 69),
        ],
        "basket_templates": [
            ["Dog Food Pedigree 3kg", "Dog Treats Jerky 80g"],
            ["Dog Food Pedigree 3kg", "Dog Treats Jerky 80g", "Pet Waste Bags (50 pcs)"],
            ["Dog Food Pedigree 3kg", "Dog Leash Nylon", "Flea Collar Dog"],
            ["Dog Food Pedigree 3kg", "Pet Bowl Stainless Steel"],
            ["Dog Food Pedigree 3kg", "Pet Waste Bags (50 pcs)"],
            ["Dog Food Pedigree 3kg", "Pet Shampoo 250ml"],
            ["Dog Food Pedigree 3kg", "Dog Toy Rubber Ball", "Dog Treats Jerky 80g"],
            ["Dog Food Pedigree 3kg", "Pet Shampoo 250ml", "Dog Nail Clipper"],
            ["Dog Food Pedigree 3kg", "Flea Collar Dog", "Pet Shampoo 250ml"],
            ["Cat Food Whiskas 1.2kg", "Cat Treats Temptations 75g"],
            ["Cat Food Whiskas 1.2kg", "Cat Litter 5L"],
            ["Cat Food Whiskas 1.2kg", "Cat Litter 5L", "Cat Toy Feather Stick"],
            ["Cat Food Whiskas 1.2kg", "Cat Scratching Pad", "Cat Treats Temptations 75g"],
            ["Cat Food Whiskas 1.2kg", "Cat Litter 5L", "Cat Scratching Pad"],
            ["Cat Food Whiskas 1.2kg", "Flea Collar Cat"],
            ["Cat Food Whiskas 1.2kg", "Pet Bowl Stainless Steel", "Cat Litter 5L"],
            ["Pet Shampoo 250ml", "Pet Bowl Stainless Steel"],
            ["Pet Shampoo 250ml", "Flea Collar Dog"],
            ["Dog Toy Rubber Ball", "Dog Treats Jerky 80g"],
            ["Cat Toy Feather Stick", "Cat Treats Temptations 75g"],
            ["Flea Collar Cat", "Cat Litter 5L", "Cat Food Whiskas 1.2kg"],
            ["Flea Collar Dog", "Dog Treats Jerky 80g", "Pet Waste Bags (50 pcs)"],
            ["Dog Nail Clipper", "Pet Shampoo 250ml", "Dog Treats Jerky 80g"],
            ["Pet Bowl Stainless Steel", "Dog Food Pedigree 3kg", "Cat Food Whiskas 1.2kg"],
        ],
    },
    "Baby & Kids": {
        "products": [
            ("Baby Diapers Pampers (44 pcs)", 299), ("Baby Wipes (80 pcs)", 49),
            ("Baby Powder Johnson 200g", 55), ("Baby Lotion Johnson 200ml", 79),
            ("Baby Bottle 250ml", 89), ("Baby Formula S-26 600g", 399),
            ("Baby Shampoo Johnson 200ml", 69), ("Teething Ring Silicone", 49),
            ("Baby Bib Cotton (3 pcs)", 59), ("Sippy Cup Toddler", 79),
            ("Baby Cereal Nestle 250g", 89), ("Diaper Cream Desitin 50g", 99),
            ("Baby Nail Scissors", 45), ("Pacifier Silicone (2 pcs)", 39),
        ],
        "basket_templates": [
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)"],
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Diaper Cream Desitin 50g"],
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Baby Powder Johnson 200g"],
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Baby Lotion Johnson 200ml"],
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Baby Powder Johnson 200g", "Diaper Cream Desitin 50g"],
            ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Baby Lotion Johnson 200ml", "Baby Powder Johnson 200g"],
            ["Baby Formula S-26 600g", "Baby Bottle 250ml"],
            ["Baby Formula S-26 600g", "Baby Cereal Nestle 250g"],
            ["Baby Formula S-26 600g", "Baby Bottle 250ml", "Baby Bib Cotton (3 pcs)"],
            ["Baby Formula S-26 600g", "Baby Cereal Nestle 250g", "Baby Bottle 250ml"],
            ["Baby Shampoo Johnson 200ml", "Baby Lotion Johnson 200ml", "Baby Powder Johnson 200g"],
            ["Baby Shampoo Johnson 200ml", "Baby Lotion Johnson 200ml"],
            ["Baby Shampoo Johnson 200ml", "Baby Powder Johnson 200g"],
            ["Baby Bottle 250ml", "Sippy Cup Toddler", "Baby Bib Cotton (3 pcs)"],
            ["Baby Bottle 250ml", "Baby Bib Cotton (3 pcs)"],
            ["Teething Ring Silicone", "Pacifier Silicone (2 pcs)", "Baby Bib Cotton (3 pcs)"],
            ["Teething Ring Silicone", "Pacifier Silicone (2 pcs)"],
            ["Baby Nail Scissors", "Baby Lotion Johnson 200ml"],
            ["Baby Nail Scissors", "Baby Shampoo Johnson 200ml", "Baby Lotion Johnson 200ml"],
            ["Sippy Cup Toddler", "Baby Cereal Nestle 250g"],
            ["Diaper Cream Desitin 50g", "Baby Powder Johnson 200g", "Baby Wipes (80 pcs)"],
            ["Baby Cereal Nestle 250g", "Baby Bottle 250ml", "Baby Bib Cotton (3 pcs)"],
        ],
    },
    "Automotive": {
        "products": [
            ("Engine Oil 4L", 399), ("Windshield Washer Fluid 1L", 35),
            ("Car Air Freshener", 39), ("Tire Pressure Gauge", 69),
            ("Car Phone Mount", 149), ("Microfiber Cloth (3 pcs)", 39),
            ("Car Shampoo 1L", 79), ("Dashboard Polish Spray", 59),
            ("Jump Starter Cable", 199), ("First Aid Kit Car", 149),
            ("Sunshade Windshield", 99), ("Car Charger USB Dual", 79),
            ("Tire Sealant Spray", 89), ("Car Vacuum Mini", 299),
        ],
        "basket_templates": [
            ["Engine Oil 4L", "Windshield Washer Fluid 1L"],
            ["Engine Oil 4L", "Tire Pressure Gauge"],
            ["Engine Oil 4L", "Windshield Washer Fluid 1L", "Tire Pressure Gauge"],
            ["Engine Oil 4L", "Tire Pressure Gauge", "Windshield Washer Fluid 1L", "Microfiber Cloth (3 pcs)"],
            ["Car Shampoo 1L", "Microfiber Cloth (3 pcs)", "Dashboard Polish Spray"],
            ["Car Shampoo 1L", "Microfiber Cloth (3 pcs)"],
            ["Car Shampoo 1L", "Dashboard Polish Spray"],
            ["Car Air Freshener", "Microfiber Cloth (3 pcs)"],
            ["Car Air Freshener", "Sunshade Windshield"],
            ["Car Phone Mount", "Car Charger USB Dual"],
            ["Car Phone Mount", "Car Charger USB Dual", "Car Air Freshener"],
            ["Tire Pressure Gauge", "Tire Sealant Spray"],
            ["Tire Pressure Gauge", "Tire Sealant Spray", "First Aid Kit Car"],
            ["Jump Starter Cable", "First Aid Kit Car"],
            ["Jump Starter Cable", "First Aid Kit Car", "Tire Sealant Spray"],
            ["Sunshade Windshield", "Car Air Freshener"],
            ["Sunshade Windshield", "Microfiber Cloth (3 pcs)"],
            ["Car Vacuum Mini", "Microfiber Cloth (3 pcs)", "Car Shampoo 1L"],
            ["Car Vacuum Mini", "Microfiber Cloth (3 pcs)"],
            ["Dashboard Polish Spray", "Microfiber Cloth (3 pcs)", "Car Air Freshener"],
            ["Windshield Washer Fluid 1L", "Microfiber Cloth (3 pcs)"],
            ["Car Charger USB Dual", "Car Air Freshener"],
        ],
    },
    "Sports & Fitness": {
        "products": [
            ("Yoga Mat 6mm", 299), ("Resistance Band Set", 199),
            ("Jump Rope Speed", 89), ("Water Bottle Sport 750ml", 99),
            ("Sweatband Wrist (2 pcs)", 39), ("Ankle Weights 1kg pair", 149),
            ("Foam Roller 45cm", 199), ("Grip Strengthener", 49),
            ("Sport Towel Microfiber", 59), ("Protein Shaker Bottle", 79),
            ("Knee Support Brace", 89), ("Athletic Tape Roll", 29),
            ("Badminton Shuttlecock (6 pcs)", 45), ("Table Tennis Balls (6 pcs)", 29),
        ],
        "basket_templates": [
            ["Yoga Mat 6mm", "Resistance Band Set"],
            ["Yoga Mat 6mm", "Foam Roller 45cm", "Sport Towel Microfiber"],
            ["Yoga Mat 6mm", "Foam Roller 45cm"],
            ["Yoga Mat 6mm", "Sport Towel Microfiber"],
            ["Yoga Mat 6mm", "Resistance Band Set", "Sport Towel Microfiber"],
            ["Jump Rope Speed", "Sweatband Wrist (2 pcs)", "Water Bottle Sport 750ml"],
            ["Jump Rope Speed", "Water Bottle Sport 750ml"],
            ["Jump Rope Speed", "Sweatband Wrist (2 pcs)"],
            ["Water Bottle Sport 750ml", "Sport Towel Microfiber"],
            ["Water Bottle Sport 750ml", "Protein Shaker Bottle"],
            ["Water Bottle Sport 750ml", "Sport Towel Microfiber", "Sweatband Wrist (2 pcs)"],
            ["Protein Shaker Bottle", "Water Bottle Sport 750ml"],
            ["Protein Shaker Bottle", "Sport Towel Microfiber"],
            ["Ankle Weights 1kg pair", "Resistance Band Set", "Grip Strengthener"],
            ["Ankle Weights 1kg pair", "Resistance Band Set"],
            ["Ankle Weights 1kg pair", "Grip Strengthener"],
            ["Knee Support Brace", "Athletic Tape Roll"],
            ["Knee Support Brace", "Athletic Tape Roll", "Sport Towel Microfiber"],
            ["Knee Support Brace", "Sweatband Wrist (2 pcs)"],
            ["Badminton Shuttlecock (6 pcs)", "Water Bottle Sport 750ml", "Sport Towel Microfiber"],
            ["Badminton Shuttlecock (6 pcs)", "Water Bottle Sport 750ml"],
            ["Table Tennis Balls (6 pcs)", "Water Bottle Sport 750ml"],
            ["Table Tennis Balls (6 pcs)", "Sport Towel Microfiber"],
            ["Foam Roller 45cm", "Knee Support Brace", "Athletic Tape Roll"],
            ["Foam Roller 45cm", "Resistance Band Set"],
            ["Grip Strengthener", "Sweatband Wrist (2 pcs)"],
            ["Resistance Band Set", "Sport Towel Microfiber", "Water Bottle Sport 750ml"],
        ],
    },
}

# Cross-category basket templates (realistic multi-department shopping trips)
cross_category_baskets = [
    # Grocery + Household (weekly big shop)
    ["White Rice 5kg", "Cooking Oil 1L", "Trash Bags 30L (20 pcs)", "Scotch-Brite Sponge (3 pcs)"],
    ["White Rice 5kg", "Cooking Oil 1L", "Soy Sauce 500ml", "Scott Toilet Paper (6 rolls)"],
    ["White Rice 5kg", "Eggs (10 pack)", "Attack Detergent 1kg", "Comfort Softener 1L"],
    ["Bread Loaf", "Butter 200g", "Kleenex Tissue (5 pack)", "Sunlight Dish Soap 500ml"],
    ["Bread Loaf", "Fresh Milk 1L", "Eggs (10 pack)", "Scott Paper Towels (2 rolls)"],
    ["Nescafe 3in1 (10 sachets)", "Fresh Milk 1L", "Scott Paper Towels (2 rolls)"],
    ["Nestle Cereal 330g", "Fresh Milk 1L", "Scott Toilet Paper (6 rolls)", "Trash Bags 30L (20 pcs)"],
    ["Spaghetti 500g", "Tomato Sauce Heinz 300g", "Scott Paper Towels (2 rolls)", "Sunlight Dish Soap 500ml"],
    ["Cooking Oil 1L", "Soy Sauce 500ml", "Sunlight Dish Soap 500ml", "Scotch-Brite Sponge (3 pcs)"],
    ["Eggs (10 pack)", "Fresh Milk 1L", "Bread Loaf", "Kleenex Tissue (5 pack)"],

    # Food + Snacks (convenience store run)
    ["Mama Instant Noodles", "Drinking Water 1.5L", "Coke 325ml"],
    ["Mama Instant Noodles", "Eggs (10 pack)", "Drinking Water 1.5L"],
    ["Bread Loaf", "Fresh Milk 1L", "Snickers Bar"],
    ["Canned Tuna Sealect", "Bread Loaf", "Oishi Green Tea 500ml"],
    ["Mama Instant Noodles", "Lay's Chips 75g", "Coke 325ml"],

    # Personal Care + Household (bathroom restock)
    ["Pantene Shampoo 400ml", "Pantene Conditioner 400ml", "Attack Detergent 1kg", "Comfort Softener 1L"],
    ["Colgate Toothpaste 150g", "Colgate Toothbrush", "Lifebuoy Hand Soap 250ml", "Kleenex Tissue (5 pack)"],
    ["Dettol Body Wash 500ml", "Lifebuoy Hand Soap 250ml", "Scott Toilet Paper (6 rolls)"],
    ["Pantene Shampoo 400ml", "Pantene Conditioner 400ml", "Kleenex Tissue (5 pack)"],
    ["Biore Facial Foam 100g", "Cotton Pads Puff (80 pcs)", "Kleenex Tissue (5 pack)"],
    ["Colgate Toothpaste 150g", "Colgate Toothbrush", "Scott Toilet Paper (6 rolls)", "Glade Air Freshener"],
    ["Head & Shoulders Shampoo 400ml", "Dettol Body Wash 500ml", "Dove Bar Soap (4 pack)", "Scott Toilet Paper (6 rolls)"],
    ["Nivea Deo Spray", "Gillette Razor (3 pcs)", "Dettol Body Wash 500ml", "Kleenex Tissue (5 pack)"],

    # Personal Care + Snacks (quick personal errand)
    ["Dettol Wet Wipes", "Drinking Water 1.5L", "Snickers Bar"],
    ["Kleenex Tissue (5 pack)", "Oishi Green Tea 500ml", "Pocky Chocolate"],
    ["Vaseline Lip Therapy", "Drinking Water 1.5L"],

    # Electronics + Snacks (convenience store electronics)
    ["USB-C Cable 1m", "Energizer AA (4 pack)", "Lay's Chips 75g", "Coke 325ml"],
    ["Energizer AA (4 pack)", "Energizer AAA (4 pack)", "Drinking Water 1.5L"],
    ["Phone Case Silicone", "Screen Protector Film", "Coke 325ml"],

    # Electronics + Office (desk setup)
    ["Logitech Wireless Mouse", "Mouse Pad", "Quantum Ballpen (5 pcs)", "Notebook A4 Campap 80pg"],
    ["LED Desk Lamp USB", "Laptop Stand Adjustable", "Post-it Sticky Notes"],
    ["USB-C Cable 1m", "Cable Organizer Box", "Tape Dispenser + Tape"],

    # Office + Snacks (office restock run)
    ["Notebook A4 Campap 80pg", "Quantum Ballpen (5 pcs)", "Drinking Water 1.5L", "Snickers Bar"],
    ["Double A A4 Paper 500 sheets", "Stabilo Highlighter Set (4)", "Oishi Green Tea 500ml"],
    ["Post-it Sticky Notes", "Quantum Ballpen (5 pcs)", "KitKat Bar", "Coke 325ml"],

    # Baby + Household (new parent shopping)
    ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Kleenex Tissue (5 pack)", "Drinking Water 1.5L"],
    ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Trash Bags 30L (20 pcs)"],
    ["Baby Formula S-26 600g", "Baby Wipes (80 pcs)", "Kleenex Tissue (5 pack)"],
    ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Baby Lotion Johnson 200ml", "Scott Toilet Paper (6 rolls)"],
    ["Baby Shampoo Johnson 200ml", "Baby Lotion Johnson 200ml", "Dove Bar Soap (4 pack)"],
    ["Baby Cereal Nestle 250g", "Fresh Milk 1L", "Nestle Cereal 330g"],

    # Baby + Personal Care (parent + baby care)
    ["Baby Shampoo Johnson 200ml", "Pantene Shampoo 400ml", "Dettol Body Wash 500ml"],
    ["Baby Diapers Pampers (44 pcs)", "Baby Wipes (80 pcs)", "Dettol Wet Wipes", "Kleenex Tissue (5 pack)"],

    # Pet + Household (pet owner essentials)
    ["Dog Food Pedigree 3kg", "Trash Bags 30L (20 pcs)", "Drinking Water 1.5L"],
    ["Cat Food Whiskas 1.2kg", "Cat Litter 5L", "Glade Air Freshener", "Trash Bags 30L (20 pcs)"],
    ["Dog Food Pedigree 3kg", "Pet Waste Bags (50 pcs)", "Trash Bags 30L (20 pcs)"],
    ["Cat Food Whiskas 1.2kg", "Cat Litter 5L", "Scott Paper Towels (2 rolls)"],
    ["Pet Shampoo 250ml", "Dettol Body Wash 500ml"],

    # Pet + Snacks (pet store + grab a snack)
    ["Dog Food Pedigree 3kg", "Dog Treats Jerky 80g", "Drinking Water 1.5L"],
    ["Cat Food Whiskas 1.2kg", "Cat Treats Temptations 75g", "Oishi Green Tea 500ml"],

    # Automotive + Snacks/Drinks (gas station stop)
    ["Engine Oil 4L", "Microfiber Cloth (3 pcs)", "Drinking Water 1.5L", "Red Bull 250ml"],
    ["Car Air Freshener", "Drinking Water 1.5L", "M150 Energy Drink"],
    ["Windshield Washer Fluid 1L", "Microfiber Cloth (3 pcs)", "Red Bull 250ml"],
    ["Car Phone Mount", "USB-C Cable 1m", "Car Charger USB Dual"],
    ["Car Shampoo 1L", "Microfiber Cloth (3 pcs)", "Drinking Water 1.5L"],

    # Sports + Snacks/Drinks (post-workout)
    ["Yoga Mat 6mm", "Water Bottle Sport 750ml", "Drinking Water 1.5L"],
    ["Jump Rope Speed", "Water Bottle Sport 750ml", "Protein Shaker Bottle", "Red Bull 250ml"],
    ["Water Bottle Sport 750ml", "Sport Towel Microfiber", "Drinking Water 1.5L", "Snickers Bar"],
    ["Resistance Band Set", "Protein Shaker Bottle", "Red Bull 250ml"],
    ["Knee Support Brace", "Athletic Tape Roll", "Drinking Water 1.5L"],

    # Sports + Personal Care (gym essentials)
    ["Water Bottle Sport 750ml", "Nivea Deo Spray", "Dettol Body Wash 500ml"],
    ["Sport Towel Microfiber", "Dettol Body Wash 500ml", "Nivea Deo Spray"],

    # Big weekly shop (food + household + personal care)
    ["White Rice 5kg", "Cooking Oil 1L", "Eggs (10 pack)", "Attack Detergent 1kg", "Scott Toilet Paper (6 rolls)"],
    ["Bread Loaf", "Fresh Milk 1L", "Colgate Toothpaste 150g", "Sunlight Dish Soap 500ml"],
    ["White Rice 5kg", "Soy Sauce 500ml", "Pantene Shampoo 400ml", "Trash Bags 30L (20 pcs)"],
    ["Eggs (10 pack)", "Fresh Milk 1L", "Dettol Body Wash 500ml", "Scott Paper Towels (2 rolls)", "Trash Bags 30L (20 pcs)"],
]

# Build lookups
price_lookup = {}
cat_lookup = {}
for cat, data in product_catalog.items():
    for name, price in data["products"]:
        price_lookup[name] = price
        cat_lookup[name] = cat

print(f"Products: {len(price_lookup)}")
print(f"Categories: {len(product_catalog)}")

# Generate baskets
customer_ids = [f"CUST_{str(i).zfill(6)}" for i in range(1, 10001)]
start_date = datetime(2023, 1, 1)
end_date = datetime(2025, 6, 30)
date_range_days = (end_date - start_date).days

cat_names = list(product_catalog.keys())
cat_weights = [22, 15, 12, 12, 10, 10, 6, 5, 4, 4]

transactions_path = os.path.join(BASE_DIR, "data", "transactions_v4.csv")
if os.path.exists(transactions_path):
    os.remove(transactions_path)
txn_header_written = False

baskets = []
n_baskets = 20000

print(f"\nGenerating {n_baskets:,} baskets...")

txn_buffer = []
FLUSH_EVERY = 10000

for i in range(n_baskets):
    if (i + 1) % 20000 == 0:
        print(f"  {i+1:,} / {n_baskets:,}")

    txn_id = f"TXN_{str(i+1).zfill(7)}"
    cust = random.choice(customer_ids)
    txn_date = start_date + timedelta(days=random.randint(0, date_range_days))
    hour = random.choices(range(8, 22), weights=[2,3,5,6,8,10,10,8,7,6,5,4,3,2])[0]
    minute = random.randint(0, 59)
    txn_dt = txn_date.replace(hour=hour, minute=minute)

    roll = random.random()
    if roll < 0.70:
        # Single-category basket from templates
        cat = random.choices(cat_names, weights=cat_weights)[0]
        template = random.choice(product_catalog[cat]["basket_templates"])
        basket_items = list(template)
        # Occasionally add 1 extra from same category (realistic: grab one more thing)
        if random.random() < 0.25:
            extras = [p[0] for p in product_catalog[cat]["products"] if p[0] not in basket_items]
            if extras:
                basket_items.append(random.choice(extras))
    else:
        # Cross-category basket from templates
        template = random.choice(cross_category_baskets)
        basket_items = list(template)

    item_details = []
    for product in basket_items:
        qty = random.choices([1, 2, 3], weights=[70, 22, 8])[0]
        price = price_lookup[product]
        item_details.append({
            "product_name": product, "category": cat_lookup[product],
            "unit_price_thb": price, "quantity": qty,
            "line_total_thb": round(price * qty, 2),
        })

    basket_total = round(sum(d["line_total_thb"] for d in item_details), 2)
    basket_product_list = [d["product_name"] for d in item_details]
    basket_category_list = list(set(d["category"] for d in item_details))

    baskets.append({
        "transaction_id": txn_id, "customer_id": cust,
        "transaction_datetime": txn_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "day_of_week": txn_dt.strftime("%A"),
        "is_weekend": 1 if txn_dt.weekday() >= 5 else 0,
        "hour_of_day": hour, "num_items": len(basket_items),
        "num_categories": len(basket_category_list),
        "basket_total_thb": basket_total,
        "all_products": json.dumps(basket_product_list),
        "all_categories": json.dumps(basket_category_list),
    })

    for d in item_details:
        txn_buffer.append({
            "transaction_id": txn_id, "customer_id": cust,
            "transaction_datetime": txn_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "day_of_week": txn_dt.strftime("%A"),
            "is_weekend": 1 if txn_dt.weekday() >= 5 else 0,
            "hour_of_day": hour, "product_name": d["product_name"],
            "product_category": d["category"],
            "unit_price_thb": d["unit_price_thb"],
            "quantity": d["quantity"], "line_total_thb": d["line_total_thb"],
            "basket_size": len(basket_items), "basket_total_thb": basket_total,
        })

    # Flush buffer to CSV periodically
    if len(txn_buffer) >= FLUSH_EVERY:
        df_buf = pd.DataFrame(txn_buffer)
        df_buf.to_csv(transactions_path, mode='a', index=False, header=not txn_header_written)
        txn_header_written = True
        txn_buffer = []

# Flush remaining
if txn_buffer:
    df_buf = pd.DataFrame(txn_buffer)
    df_buf.to_csv(transactions_path, mode='a', index=False, header=not txn_header_written)
    txn_buffer = []

df_baskets = pd.DataFrame(baskets)

print(f"Baskets: {len(df_baskets):,}")
print(f"Transactions: written to CSV incrementally")

# Co-occurrence
print("\nComputing co-occurrence...")
pair_counts = Counter()
product_basket_count = Counter()
total_baskets = len(df_baskets)

for _, row in df_baskets.iterrows():
    prods = json.loads(row["all_products"])
    for p in prods:
        product_basket_count[p] += 1
    for a, b in combinations(sorted(set(prods)), 2):
        pair_counts[(a, b)] += 1

# Basket completion training pairs (sampled to keep manageable)
print("Generating training pairs...")
completion_rows = []
comp_id = 0
max_pairs = 300000

for _, row in df_baskets.iterrows():
    if comp_id >= max_pairs:
        break
    prods = json.loads(row["all_products"])
    unique_prods = list(set(prods))
    if len(unique_prods) < 2:
        continue

    for split_size in range(1, min(len(unique_prods), 4)):
        if comp_id >= max_pairs:
            break
        if len(unique_prods) > 4 and split_size > 1 and random.random() > 0.3:
            continue

        random.shuffle(unique_prods)
        input_items = sorted(unique_prods[:split_size])
        target_items = sorted(unique_prods[split_size:])

        for target in target_items:
            if comp_id >= max_pairs:
                break
            scores = []
            for inp in input_items:
                pair_key = tuple(sorted([inp, target]))
                co_count = pair_counts.get(pair_key, 0)
                inp_count = product_basket_count.get(inp, 1)
                scores.append(co_count / inp_count)
            avg_score = sum(scores) / len(scores) if scores else 0
            pop_score = product_basket_count.get(target, 0) / total_baskets
            confidence = round(min(0.70 * avg_score + 0.30 * pop_score, 1.0), 4)

            comp_id += 1
            completion_rows.append({
                "sample_id": comp_id, "transaction_id": row["transaction_id"],
                "cart_items": json.dumps(input_items), "cart_size": len(input_items),
                "cart_categories": json.dumps(list(set(cat_lookup[p] for p in input_items))),
                "recommended_product": target,
                "recommended_category": cat_lookup[target],
                "co_occurrence_score": round(avg_score, 4),
                "popularity_score": round(pop_score, 4),
                "confidence_score": confidence, "label": 1,
            })

df_completion = pd.DataFrame(completion_rows)
print(f"Positive pairs: {len(df_completion):,}")

# Negatives
print("Generating negative samples...")
neg_rows = []
all_products_list = list(price_lookup.keys())
n_neg = min(len(df_completion), 150000)

for _ in range(n_neg):
    basket_idx = random.randint(0, len(df_baskets) - 1)
    row = df_baskets.iloc[basket_idx]
    prods = set(json.loads(row["all_products"]))
    if len(prods) < 2:
        continue
    input_items = sorted(list(prods)[:max(1, len(prods)//2)])
    neg = random.choice([p for p in all_products_list if p not in prods])

    scores = []
    for inp in input_items:
        pair_key = tuple(sorted([inp, neg]))
        co_count = pair_counts.get(pair_key, 0)
        inp_count = product_basket_count.get(inp, 1)
        scores.append(co_count / inp_count)
    avg_score = sum(scores) / len(scores) if scores else 0
    pop_score = product_basket_count.get(neg, 0) / total_baskets

    comp_id += 1
    neg_rows.append({
        "sample_id": comp_id, "transaction_id": "NEGATIVE",
        "cart_items": json.dumps(input_items), "cart_size": len(input_items),
        "cart_categories": json.dumps(list(set(cat_lookup[p] for p in input_items))),
        "recommended_product": neg, "recommended_category": cat_lookup[neg],
        "co_occurrence_score": round(avg_score, 4),
        "popularity_score": round(pop_score, 4),
        "confidence_score": round(min(0.70 * avg_score + 0.30 * pop_score, 1.0), 4),
        "label": 0,
    })

df_neg = pd.DataFrame(neg_rows)
df_training = pd.concat([df_completion, df_neg], ignore_index=True).sample(frac=1, random_state=42).reset_index(drop=True)
print(f"Total training: {len(df_training):,} (pos: {len(df_completion):,}, neg: {len(df_neg):,})")

# Product catalog
product_meta = []
for cat, data in product_catalog.items():
    for name, price in data["products"]:
        product_meta.append({
            "product_name": name, "category": cat, "unit_price_thb": price,
            "price_tier": "budget" if price < 30 else ("mid" if price < 100 else "premium"),
            "basket_frequency": product_basket_count.get(name, 0),
            "basket_frequency_pct": round(product_basket_count.get(name, 0) / total_baskets * 100, 2),
        })
df_meta = pd.DataFrame(product_meta)

# Co-occurrence matrix
top_pairs = pair_counts.most_common(500)
pair_rows = []
for (a, b), count in top_pairs:
    a_count = product_basket_count[a]
    b_count = product_basket_count[b]
    pair_rows.append({
        "product_a": a, "category_a": cat_lookup[a],
        "product_b": b, "category_b": cat_lookup[b],
        "co_occurrence_count": count,
        "support": round(count / total_baskets, 4),
        "confidence_a_then_b": round(count / a_count, 4),
        "confidence_b_then_a": round(count / b_count, 4),
        "lift": round((count / total_baskets) / ((a_count / total_baskets) * (b_count / total_baskets)), 4) if a_count > 0 and b_count > 0 else 0,
    })
df_pairs = pd.DataFrame(pair_rows)

# Save - large files as CSV, reference sheets as Excel
print("\nSaving files...")
data_dir = os.path.join(BASE_DIR, "data")

# Large files -> CSV (memory efficient)
df_baskets.to_csv(os.path.join(data_dir, "baskets_v4.csv"), index=False)
print(f"  baskets_v4.csv ({len(df_baskets):,} rows)")

print(f"  transactions_v4.csv (written incrementally)")

df_training.to_csv(os.path.join(data_dir, "training_pairs_v4.csv"), index=False)
print(f"  training_pairs_v4.csv ({len(df_training):,} rows)")

# Smaller reference sheets -> Excel
output_path = os.path.join(data_dir, "reference_data_v4.xlsx")
with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    df_pairs.to_excel(writer, sheet_name="Co_Occurrence_Matrix", index=False)
    df_meta.to_excel(writer, sheet_name="Product_Catalog", index=False)

wb = load_workbook(output_path)
hf = Font(bold=True, color="FFFFFF", name="Arial", size=11)
hfill = PatternFill("solid", fgColor="1B3A5C")
df_font = Font(name="Arial", size=10)
thin = Border(left=Side(style="thin", color="CCCCCC"), right=Side(style="thin", color="CCCCCC"),
              top=Side(style="thin", color="CCCCCC"), bottom=Side(style="thin", color="CCCCCC"))
for sn in wb.sheetnames:
    ws = wb[sn]
    for col in ws.iter_cols(min_row=1, max_row=1):
        for cell in col:
            cell.font = hf; cell.fill = hfill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"
wb.save(output_path)
print(f"  reference_data_v4.xlsx (co-occurrence + catalog)")

print(f"\n{'='*60}")
print(f"DATASET v4 SUMMARY")
print(f"{'='*60}")
print(f"Baskets:         {len(df_baskets):>10,}")
print(f"Training pairs:  {len(df_training):>10,}")
print(f"Co-occ pairs:    {len(df_pairs):>10,}")
print(f"Products:        {len(df_meta):>10}")
print(f"Categories:      {df_meta['category'].nunique():>10}")
print(f"Customers:       {df_baskets['customer_id'].nunique():>10,}")
print(f"Avg basket size: {df_baskets['num_items'].mean():>10.1f}")
print(f"Avg basket THB:  {df_baskets['basket_total_thb'].mean():>10.0f}")
print(f"Price range:     {df_meta['unit_price_thb'].min():.0f} - {df_meta['unit_price_thb'].max():.0f} THB")
print(f"Date range:      {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
print(f"Saved to: {data_dir}/")
print(f"{'='*60}")
