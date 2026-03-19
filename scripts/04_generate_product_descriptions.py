"""
Generate a clean product catalog with rich functional descriptions.
These descriptions are what the sentence transformer will embed for FAISS.
No name bias - products are described by what they ARE and how they're USED.
"""

import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

product_descriptions = [
    # ═══ Food & Beverages ═══
    {
        "product_name": "Mama Instant Noodles",
        "brand": "Mama",
        "category": "Food & Beverages",
        "subcategory": "Instant Noodles",
        "unit_price_thb": 6,
        "description": "Instant noodles, Thai flavor, quick single-serving hot soup meal. Requires boiling water, cooks in 3 minutes. Often eaten with a cracked egg, seasoned with soy sauce or fish sauce. Popular as a late-night snack or budget quick meal. Commonly paired with eggs, soy sauce, fish sauce, and drinking water. Savory, salty broth with wheat noodles. Shelf-stable dry food, lightweight, individually packaged."
    },
    {
        "product_name": "White Rice 5kg",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Rice & Grains",
        "unit_price_thb": 155,
        "description": "White jasmine rice, large 5 kilogram bag, staple grain for daily Thai cooking. Serves as the base for most home-cooked meals. Requires a rice cooker or pot to prepare. Commonly paired with stir-fried dishes, curries, soups, and fried eggs. Used with cooking oil, soy sauce, fish sauce, and various proteins like canned tuna or eggs. Dry grain, long shelf life, stored in a cool dry place. Essential household pantry item purchased weekly or bi-weekly."
    },
    {
        "product_name": "Cooking Oil 1L",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Cooking Oil",
        "unit_price_thb": 48,
        "description": "Vegetable cooking oil, 1 liter bottle, used for frying, stir-frying, and sauteing. Essential cooking ingredient for preparing almost any Thai or Asian dish. Used daily in the kitchen for cooking eggs, stir-fried vegetables, fried rice, and deep-frying snacks. Commonly purchased alongside rice, soy sauce, fish sauce, and eggs. Liquid oil in a plastic bottle, pantry staple, lasts several weeks with regular use."
    },
    {
        "product_name": "Soy Sauce 500ml",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Condiment",
        "unit_price_thb": 22,
        "description": "Soy sauce, 500ml bottle, salty fermented condiment used for seasoning stir-fries, fried rice, noodle dishes, marinades, and dipping sauces. Core ingredient in Thai and Asian cooking. Commonly paired with cooking oil, fish sauce, rice, instant noodles, and eggs. Adds umami and saltiness to savory dishes. Liquid condiment in a glass or plastic bottle. Pantry staple used almost daily in Thai households."
    },
    {
        "product_name": "Fish Sauce 300ml",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Condiment",
        "unit_price_thb": 18,
        "description": "Fish sauce, 300ml bottle, pungent fermented fish condiment essential to Thai cooking. Used for seasoning soups, curries, stir-fries, papaya salad, and dipping sauces. Adds deep salty umami flavor. Often used together with soy sauce, lime, chili. Commonly purchased alongside rice, cooking oil, soy sauce, and fresh ingredients. Liquid condiment, strong aroma, stored at room temperature. Fundamental Thai kitchen ingredient."
    },
    {
        "product_name": "Eggs (10 pack)",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Fresh Protein",
        "unit_price_thb": 42,
        "description": "Fresh chicken eggs, pack of 10, versatile cooking ingredient. Used for frying, boiling, scrambling, making omelets, adding to instant noodles, baking, and as a protein source in stir-fried dishes and fried rice. One of the most frequently purchased grocery items. Commonly bought with instant noodles, rice, cooking oil, soy sauce, bread, and butter. Perishable, requires refrigeration, consumed within 1-2 weeks."
    },
    {
        "product_name": "Fresh Milk 1L",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Dairy",
        "unit_price_thb": 36,
        "description": "Fresh pasteurized milk, 1 liter carton, cold dairy beverage. Consumed as a drink, poured over cereal, added to coffee or tea, used in baking and cooking. Commonly purchased with bread, butter, cereal, and coffee. Breakfast staple for families. Perishable, must be refrigerated, consumed within a week of opening. Good source of calcium and protein."
    },
    {
        "product_name": "Bread Loaf",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Bakery",
        "unit_price_thb": 29,
        "description": "Sliced white bread loaf, soft sandwich bread for daily breakfast. Used for making toast, sandwiches, with butter and jam, or as a side with eggs. Commonly purchased alongside butter, milk, eggs, and coffee. Breakfast and snack item for the whole family. Perishable, best consumed within 3-5 days, stored at room temperature or refrigerated."
    },
    {
        "product_name": "Butter 200g",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Dairy",
        "unit_price_thb": 55,
        "description": "Salted butter, 200 gram block, dairy spread and cooking fat. Used on toast and bread, in baking cakes and cookies, for pan-frying, and adding richness to dishes. Commonly purchased with bread, milk, eggs, and flour. Breakfast spread and baking ingredient. Perishable, must be refrigerated. Rich creamy flavor, solid at cold temperature, melts when heated."
    },
    {
        "product_name": "Nescafe 3in1 (10 sachets)",
        "brand": "Nescafe",
        "category": "Food & Beverages",
        "subcategory": "Coffee",
        "unit_price_thb": 69,
        "description": "Instant coffee sachets, 3-in-1 mix containing coffee, sugar, and creamer in each packet. Just add hot water for a quick coffee drink. Morning beverage, office drink, or afternoon pick-me-up. Commonly purchased with milk, bread, and breakfast items. 10 individually wrapped sachets per box. Shelf-stable, lightweight, convenient for home and workplace. Sweet, creamy coffee taste."
    },
    {
        "product_name": "Oishi Green Tea 500ml",
        "brand": "Oishi",
        "category": "Food & Beverages",
        "subcategory": "Ready-to-Drink Beverage",
        "unit_price_thb": 20,
        "description": "Ready-to-drink green tea, 500ml plastic bottle, chilled sweet tea beverage. Light refreshing drink, lightly sweetened, popular in Thailand. Grab-and-go drink from convenience stores. Often bought as a casual drink with snacks like chocolate bars, chips, or sandwiches. Cold beverage, best served chilled. Single-serving bottle, consumed immediately."
    },
    {
        "product_name": "Drinking Water 1.5L",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Water",
        "unit_price_thb": 10,
        "description": "Purified drinking water, 1.5 liter plastic bottle, basic hydration. The most universal purchase item, bought alongside virtually anything. Commonly added to baskets containing instant noodles, snacks, or any quick meal. Essential daily consumable. Room temperature or chilled. Extremely low cost, high frequency purchase, often bought in multiples."
    },
    {
        "product_name": "Coke 325ml",
        "brand": "Coca-Cola",
        "category": "Food & Beverages",
        "subcategory": "Carbonated Beverage",
        "unit_price_thb": 14,
        "description": "Carbonated cola soft drink, 325ml can, sweet fizzy beverage. Consumed as a refreshment with meals, snacks, or on its own. Commonly paired with frozen pizza, chips, chocolate, and other snack foods. Popular with casual eating occasions, movie nights, and parties. Served cold. Single-serving can, consumed immediately. Sweet, caffeinated, carbonated."
    },
    {
        "product_name": "Lay's Chips 75g",
        "brand": "Lay's",
        "category": "Food & Beverages",
        "subcategory": "Snack",
        "unit_price_thb": 30,
        "description": "Potato chips, 75 gram bag, crispy salty snack food. Casual snacking item for watching TV, parties, or between meals. Commonly purchased with cola, other soft drinks, chocolate bars, and dip sauces. Savory, crunchy, individually packaged. Shelf-stable, room temperature storage. Often bought impulsively at convenience stores alongside beverages."
    },
    {
        "product_name": "Snickers Bar",
        "brand": "Snickers",
        "category": "Food & Beverages",
        "subcategory": "Confectionery",
        "unit_price_thb": 25,
        "description": "Chocolate candy bar with caramel, nougat, and peanuts. Sweet treat, snack, or quick energy boost. Commonly purchased with other snacks like chips, soft drinks, green tea, or as an add-on at checkout. Individual wrapper, grab-and-go item. Stored at room temperature, but best kept cool. Impulse purchase at convenience stores."
    },
    {
        "product_name": "CP Frozen Pizza",
        "brand": "CP",
        "category": "Food & Beverages",
        "subcategory": "Frozen Ready Meal",
        "unit_price_thb": 99,
        "description": "Frozen pizza, ready-to-heat meal, bake in oven or microwave for a quick dinner or snack. Cheese and toppings on a pre-made crust. Commonly purchased with cola, chips, and other snack items for a casual meal or movie night. Stored in the freezer, requires heating before eating. Convenient meal replacement when you do not want to cook."
    },
    {
        "product_name": "Canned Tuna Sealect",
        "brand": "Sealect",
        "category": "Food & Beverages",
        "subcategory": "Canned Protein",
        "unit_price_thb": 29,
        "description": "Canned tuna in oil or brine, ready-to-eat protein source. Used in sandwiches, salads, mixed with rice, or eaten straight from the can. Commonly purchased with rice, bread, pasta, and soy sauce. Long shelf life, pantry staple, convenient protein. Affordable source of protein and omega-3. Often bought for quick home meals when fresh ingredients are not available."
    },
    {
        "product_name": "Spaghetti 500g",
        "brand": "Generic",
        "category": "Food & Beverages",
        "subcategory": "Pasta",
        "unit_price_thb": 32,
        "description": "Dried spaghetti pasta, 500 gram pack, Italian-style long wheat noodles. Requires boiling in water for 8-10 minutes. Served with tomato sauce, meat sauce, carbonara, or pesto. Commonly purchased with tomato sauce, canned tuna, cheese, and cooking oil. Western-style home cooking ingredient. Dry shelf-stable product, stored in pantry. Different shopping context from Asian instant noodles despite both being noodle products."
    },
    {
        "product_name": "Tomato Sauce Heinz 300g",
        "brand": "Heinz",
        "category": "Food & Beverages",
        "subcategory": "Pasta Sauce",
        "unit_price_thb": 39,
        "description": "Tomato-based pasta sauce, 300 gram can or jar, ready-made sauce for spaghetti, pasta, and pizza. Western cooking condiment, not used in Thai dishes. Commonly purchased with spaghetti pasta, canned tuna, and cheese. Heat and pour over cooked pasta. Convenience product for Western-style home cooking. Stored in pantry, refrigerate after opening."
    },
    {
        "product_name": "Nestle Cereal 330g",
        "brand": "Nestle",
        "category": "Food & Beverages",
        "subcategory": "Breakfast Cereal",
        "unit_price_thb": 89,
        "description": "Breakfast cereal, 330 gram box, crunchy grain flakes or clusters eaten with cold milk. Morning breakfast food for children and adults. Commonly purchased with fresh milk, and sometimes alongside bread and butter as part of a breakfast shopping trip. Pour into a bowl, add milk, eat immediately. Shelf-stable dry food, stored in pantry, lasts several weeks once opened."
    },

    # ═══ Stationery & Office ═══
    {
        "product_name": "Pencil 2B Mongol (12 pcs)",
        "brand": "Mongol",
        "category": "Stationery & Office",
        "subcategory": "Writing Instrument",
        "unit_price_thb": 30,
        "description": "Graphite pencils, pack of 12, 2B softness grade, wooden barrel writing instruments. Used for writing, drawing, sketching, taking notes, and taking exams. Requires sharpening. Commonly purchased with erasers, notebooks, rulers, and sharpeners as part of a school or office supply shopping trip. Essential student item for primary and secondary school. Marks can be erased, suitable for draft work and math."
    },
    {
        "product_name": "Quantum Ballpen (5 pcs)",
        "brand": "Quantum",
        "category": "Stationery & Office",
        "subcategory": "Writing Instrument",
        "unit_price_thb": 25,
        "description": "Ballpoint pens, pack of 5, blue or black ink, click-type retractable pens for everyday writing. Used in offices, schools, and homes for writing documents, signing papers, and note-taking. Commonly purchased with notebooks, correction tape, highlighters, and sticky notes. Permanent ink, cannot be erased. Office and school essential, consumed regularly and replaced frequently."
    },
    {
        "product_name": "Notebook A4 Campap 80pg",
        "brand": "Campap",
        "category": "Stationery & Office",
        "subcategory": "Paper Product",
        "unit_price_thb": 19,
        "description": "A4 size lined notebook, 80 pages, spiral or stapled binding. Used for taking class notes, meeting notes, journaling, making lists, and general writing. Commonly purchased with pens, pencils, erasers, and highlighters as part of a study or office supply run. Student and office essential. Paper product, lightweight, portable, fits in a school bag or briefcase."
    },
    {
        "product_name": "Double A A4 Paper 500 sheets",
        "brand": "Double A",
        "category": "Stationery & Office",
        "subcategory": "Printing Paper",
        "unit_price_thb": 99,
        "description": "A4 copy paper, 500 sheets per ream, 80gsm white paper for printing, photocopying, and faxing. Office essential for document production. Commonly purchased with staplers, staples, file folders, and binder clips as part of an office supply restocking trip. Used in laser and inkjet printers. Heavy bulk item. Purchased by offices regularly, consumed quickly in busy environments."
    },
    {
        "product_name": "Eraser Pack (3 pcs)",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Correction Tool",
        "unit_price_thb": 10,
        "description": "Rubber erasers, pack of 3, soft white or pink erasers for removing pencil marks from paper. Essential companion to pencils. Used by students for correcting mistakes in writing, drawing, and math work. Commonly purchased alongside pencils, notebooks, and rulers. Small, lightweight, fits in a pencil case. Wears down with use and needs regular replacement."
    },
    {
        "product_name": "Ruler 30cm",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Measuring Tool",
        "unit_price_thb": 12,
        "description": "Plastic ruler, 30 centimeters long, transparent with metric markings. Used for drawing straight lines, measuring lengths, and geometry work. Essential school supply for math and art classes. Commonly purchased with pencils, erasers, and notebooks as part of a school supply set. Durable, lightweight, fits in a pencil case or school bag."
    },
    {
        "product_name": "Stabilo Highlighter Set (4)",
        "brand": "Stabilo",
        "category": "Stationery & Office",
        "subcategory": "Marking Tool",
        "unit_price_thb": 65,
        "description": "Highlighter markers, set of 4 fluorescent colors (yellow, pink, green, orange), chisel tip for marking important text. Used for studying, reviewing documents, annotating textbooks, and organizing notes by color. Commonly purchased with pens, notebooks, and sticky notes. Popular among students preparing for exams and office workers reviewing documents."
    },
    {
        "product_name": "Post-it Sticky Notes",
        "brand": "Post-it",
        "category": "Stationery & Office",
        "subcategory": "Adhesive Paper",
        "unit_price_thb": 35,
        "description": "Self-adhesive removable notes, small square yellow or colored pads. Used for leaving reminders, bookmarking pages, writing quick messages, and organizing tasks on a desk or monitor. Commonly purchased with pens, highlighters, and notebooks. Office and study productivity tool. Repositionable adhesive, does not damage surfaces. Consumed quickly in busy environments."
    },
    {
        "product_name": "Binder Clips Box",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Fastening Supply",
        "unit_price_thb": 15,
        "description": "Metal binder clips, box of assorted sizes, spring-loaded clips for holding stacks of paper together. Used in offices for organizing documents, binding reports, and keeping loose papers together. Commonly purchased with file folders, paper clips, and copy paper. More secure than paper clips for thick document stacks. Reusable metal construction, durable."
    },
    {
        "product_name": "Kangaro Stapler",
        "brand": "Kangaro",
        "category": "Stationery & Office",
        "subcategory": "Fastening Tool",
        "unit_price_thb": 55,
        "description": "Desktop stapler, standard size, staples up to 20-25 sheets of paper. Used for permanently binding documents, reports, handouts, and paper sets. Essential office desk tool. Commonly purchased with staples refills, copy paper, and file folders. One-time purchase that lasts years. Requires compatible staple refills to operate."
    },
    {
        "product_name": "Staples Box (1000)",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Fastening Supply",
        "unit_price_thb": 12,
        "description": "Standard staples, box of 1000, metal wire staples compatible with standard desktop staplers. Consumable refill for staplers. Commonly purchased together with a stapler, or as a replacement when the previous box runs out. Also bought alongside copy paper and file folders during office restocking. Small, inexpensive, essential office consumable."
    },
    {
        "product_name": "Scissors Tombow",
        "brand": "Tombow",
        "category": "Stationery & Office",
        "subcategory": "Cutting Tool",
        "unit_price_thb": 35,
        "description": "Office scissors, stainless steel blades with plastic handles, for cutting paper, tape, and craft materials. Used in offices, schools, and homes for document trimming, crafting, opening packages, and art projects. Commonly purchased with glue sticks, copy paper, and craft supplies. Durable, long-lasting tool. One-time purchase."
    },
    {
        "product_name": "Glue Stick UHU (2 pcs)",
        "brand": "UHU",
        "category": "Stationery & Office",
        "subcategory": "Adhesive",
        "unit_price_thb": 25,
        "description": "Solid glue sticks, pack of 2, twist-up applicator for paper and cardboard bonding. Used for school art projects, crafting, scrapbooking, and sticking paper items together. Clean, non-messy application. Commonly purchased with scissors, copy paper, and colored paper. School supply for children's craft activities. Dries clear, washable, safe for children."
    },
    {
        "product_name": "Correction Tape Pentel",
        "brand": "Pentel",
        "category": "Stationery & Office",
        "subcategory": "Correction Tool",
        "unit_price_thb": 19,
        "description": "Correction tape, dry white tape roller for covering pen mistakes on paper. Alternative to liquid correction fluid, dries instantly, can write over immediately. Commonly purchased with ballpoint pens, notebooks, and highlighters. Essential for students and office workers who write in pen. Small, portable, fits in a pencil case. Consumable, needs replacement when tape runs out."
    },
    {
        "product_name": "Clear File Folder Pack (10)",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Filing Supply",
        "unit_price_thb": 45,
        "description": "Clear plastic file folders, pack of 10, transparent document sleeves for organizing and protecting papers. Used for filing reports, storing important documents, and organizing school handouts. Commonly purchased with binder clips, paper clips, copy paper, and staplers during office organization. Protects documents from dirt and folding. Reusable."
    },
    {
        "product_name": "Whiteboard Marker Set (4)",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Writing Instrument",
        "unit_price_thb": 55,
        "description": "Whiteboard markers, set of 4 colors (black, blue, red, green), dry-erase markers for writing on whiteboards. Used in classrooms, meeting rooms, and home offices for presentations, teaching, brainstorming, and note-taking. Commonly purchased with erasers and whiteboard cleaning supplies. Erasable with a dry cloth. Consumable, ink dries out over time and needs replacement."
    },
    {
        "product_name": "Casio Calculator FX-991",
        "brand": "Casio",
        "category": "Stationery & Office",
        "subcategory": "Electronic Device",
        "unit_price_thb": 189,
        "description": "Scientific calculator, advanced functions including trigonometry, statistics, matrices, and complex numbers. Used by students in high school and university for math, physics, engineering, and science courses. Commonly purchased with notebooks and pens as part of a back-to-school shopping trip. Battery or solar powered. One-time purchase that lasts many years."
    },
    {
        "product_name": "Desk Organizer",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Storage",
        "unit_price_thb": 89,
        "description": "Desktop organizer with multiple compartments for pens, pencils, scissors, paper clips, sticky notes, and other small office supplies. Keeps a desk tidy and organized. Commonly purchased with paper clips, binder clips, and tape dispensers as part of an office setup or desk makeover. One-time purchase, durable construction."
    },
    {
        "product_name": "Paper Clips Box (100)",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Fastening Supply",
        "unit_price_thb": 10,
        "description": "Metal paper clips, box of 100, standard size wire clips for temporarily holding a few sheets of paper together. Basic office supply used for attaching notes, grouping pages, and light document organization. Commonly purchased with binder clips, file folders, and desk organizers. Reusable, lightweight, inexpensive office consumable."
    },
    {
        "product_name": "Tape Dispenser + Tape",
        "brand": "Generic",
        "category": "Stationery & Office",
        "subcategory": "Adhesive Tool",
        "unit_price_thb": 29,
        "description": "Desktop tape dispenser with one roll of transparent adhesive tape included. Used for sealing envelopes, taping papers together, gift wrapping, and general office tasks. Commonly purchased with scissors, glue sticks, and wrapping supplies. Weighted base stays on desk. Tape refills available separately. Standard office desk item."
    },

    # ═══ Personal Care ═══
    {
        "product_name": "Pantene Shampoo 400ml",
        "brand": "Pantene",
        "category": "Personal Care",
        "subcategory": "Hair Care",
        "unit_price_thb": 109,
        "description": "Hair shampoo, 400ml bottle, liquid cleanser for washing hair. Used in the shower or bath to remove oil, dirt, and product buildup from hair and scalp. Commonly purchased together with conditioner, body wash, and other bathroom products. Lathers with water, rinse out. Used every 1-2 days. Bathroom essential, replaced monthly. Almost always bought with matching conditioner."
    },
    {
        "product_name": "Pantene Conditioner 400ml",
        "brand": "Pantene",
        "category": "Personal Care",
        "subcategory": "Hair Care",
        "unit_price_thb": 109,
        "description": "Hair conditioner, 400ml bottle, liquid hair treatment applied after shampooing. Softens, detangles, and moisturizes hair. Used in the shower, left on for 1-2 minutes then rinsed out. Almost always purchased together with shampoo from the same brand. Commonly bought alongside body wash and other shower products. Bathroom essential, replaced monthly."
    },
    {
        "product_name": "Dettol Body Wash 500ml",
        "brand": "Dettol",
        "category": "Personal Care",
        "subcategory": "Body Care",
        "unit_price_thb": 89,
        "description": "Antibacterial body wash, 500ml bottle, liquid soap for cleansing the body during shower or bath. Applied to wet skin with hands or a loofah, lathers up, then rinsed off. Commonly purchased with shampoo, conditioner, and hand soap as part of a bathroom restocking trip. Also bought with deodorant. Daily hygiene essential, replaced monthly."
    },
    {
        "product_name": "Colgate Toothpaste 150g",
        "brand": "Colgate",
        "category": "Personal Care",
        "subcategory": "Oral Care",
        "unit_price_thb": 45,
        "description": "Fluoride toothpaste, 150 gram tube, mint-flavored paste for cleaning teeth. Used twice daily with a toothbrush for oral hygiene, preventing cavities, and freshening breath. Almost always purchased together with a toothbrush. Commonly bought alongside hand soap and other personal hygiene items. Bathroom essential, replaced every 1-2 months. Squeezed onto toothbrush bristles."
    },
    {
        "product_name": "Colgate Toothbrush",
        "brand": "Colgate",
        "category": "Personal Care",
        "subcategory": "Oral Care",
        "unit_price_thb": 25,
        "description": "Manual toothbrush with soft or medium bristles and ergonomic handle. Used with toothpaste twice daily for brushing teeth. Almost always purchased together with toothpaste. Commonly bought alongside hand soap and other hygiene products. Should be replaced every 3 months. Individual use item, each family member needs their own."
    },
    {
        "product_name": "Lifebuoy Hand Soap 250ml",
        "brand": "Lifebuoy",
        "category": "Personal Care",
        "subcategory": "Hand Care",
        "unit_price_thb": 35,
        "description": "Liquid hand soap, 250ml pump bottle, antibacterial formula for washing hands. Placed next to bathroom and kitchen sinks. Used multiple times daily before meals, after using the toilet, and when hands are dirty. Commonly purchased with toothpaste, toothbrush, body wash, and other bathroom restocking items. Household hygiene essential shared by all family members."
    },
    {
        "product_name": "Biore Facial Foam 100g",
        "brand": "Biore",
        "category": "Personal Care",
        "subcategory": "Skincare",
        "unit_price_thb": 99,
        "description": "Facial cleansing foam, 100 gram tube, gentle face wash for removing dirt, oil, and makeup from facial skin. Squeeze onto hands, lather with water, massage onto face, rinse. Used morning and evening as the first step of a skincare routine. Commonly purchased with moisturizer, sunscreen, and cotton pads as part of a skincare shopping trip. More specialized than body wash, specifically for facial skin."
    },
    {
        "product_name": "Nivea Moisturizer 50ml",
        "brand": "Nivea",
        "category": "Personal Care",
        "subcategory": "Skincare",
        "unit_price_thb": 145,
        "description": "Facial moisturizer cream, 50ml jar or tube, hydrating skin cream applied after cleansing. Keeps facial skin soft and hydrated, prevents dryness. Used morning and evening after washing face. Commonly purchased with facial cleanser, sunscreen, and cotton pads as part of a skincare routine shopping trip. Skincare essential, especially in air-conditioned environments."
    },
    {
        "product_name": "Biore Sunscreen SPF50",
        "brand": "Biore",
        "category": "Personal Care",
        "subcategory": "Skincare",
        "unit_price_thb": 199,
        "description": "Facial sunscreen, SPF50 PA+++ protection, lightweight lotion or gel applied to face and exposed skin before going outdoors. Protects against UV rays, prevents sunburn and skin damage. Applied every morning as the last step of skincare before makeup. Commonly purchased with facial cleanser, moisturizer, and lip balm. Essential in tropical climates like Thailand. Reapply every 2-3 hours when outdoors."
    },
    {
        "product_name": "Nivea Deo Spray",
        "brand": "Nivea",
        "category": "Personal Care",
        "subcategory": "Body Care",
        "unit_price_thb": 79,
        "description": "Deodorant spray, aerosol can, applied to underarms to prevent body odor and reduce sweating. Used daily after showering. Commonly purchased with body wash, razor, and other grooming products. Essential personal grooming item in hot climates. Spray and let dry before dressing. Lasts several weeks per can."
    },
    {
        "product_name": "Cotton Pads Puff (80 pcs)",
        "brand": "Generic",
        "category": "Personal Care",
        "subcategory": "Skincare Accessory",
        "unit_price_thb": 29,
        "description": "Soft cotton pads, pack of 80, round flat pads for applying toner, removing makeup, and applying skincare products to the face. Essential skincare tool used daily with facial cleanser and toner. Commonly purchased with facial cleanser, moisturizer, and sunscreen as part of a skincare shopping trip. Disposable, single-use. Soft and gentle on facial skin."
    },
    {
        "product_name": "Kleenex Tissue (5 pack)",
        "brand": "Kleenex",
        "category": "Personal Care",
        "subcategory": "Paper Product",
        "unit_price_thb": 59,
        "description": "Facial tissue, 5 boxes bundled, soft disposable paper tissues for blowing nose, wiping face, cleaning up small spills, and general personal hygiene. Used at home, office, and in the car. Commonly purchased with wet wipes, toilet paper, and other household paper products. Essential household consumable, used daily by all family members. Soft, absorbent, disposable."
    },
    {
        "product_name": "Dettol Wet Wipes",
        "brand": "Dettol",
        "category": "Personal Care",
        "subcategory": "Hygiene Accessory",
        "unit_price_thb": 29,
        "description": "Antibacterial wet wipes, pre-moistened disposable cloths for cleaning hands and surfaces when soap and water are not available. Used on the go, while traveling, at restaurants, and for quick hand cleaning. Commonly purchased with tissues and other portable hygiene products. Convenient, portable, individually or resealable pack. Disinfecting formula."
    },
    {
        "product_name": "Gillette Razor (3 pcs)",
        "brand": "Gillette",
        "category": "Personal Care",
        "subcategory": "Grooming",
        "unit_price_thb": 65,
        "description": "Disposable razors, pack of 3, for shaving facial hair, legs, or body hair. Used with water and shaving cream or soap. Commonly purchased with deodorant, body wash, and other grooming products. Male grooming essential, also used by women for leg shaving. Disposable, each razor lasts a few uses before dulling. Requires careful use to avoid cuts."
    },
    {
        "product_name": "Vaseline Lip Therapy",
        "brand": "Vaseline",
        "category": "Personal Care",
        "subcategory": "Lip Care",
        "unit_price_thb": 39,
        "description": "Lip balm, small tin or tube, petroleum-based moisturizer for dry and chapped lips. Applied directly to lips throughout the day as needed. Commonly purchased with sunscreen, moisturizer, and other skincare products. Portable, fits in a pocket or handbag. Especially useful in air-conditioned environments and during cold or dry weather. Unisex personal care item."
    },

    # ═══ Household & Cleaning ═══
    {
        "product_name": "Sunlight Dish Soap 500ml",
        "brand": "Sunlight",
        "category": "Household & Cleaning",
        "subcategory": "Kitchen Cleaning",
        "unit_price_thb": 29,
        "description": "Liquid dish soap, 500ml bottle, concentrated detergent for washing dishes, pots, pans, and kitchen utensils by hand. Apply to a wet sponge, scrub dishes, rinse with water. Commonly purchased with sponges, paper towels, and trash bags as part of a kitchen supply restocking trip. Essential kitchen consumable, replaced every 2-4 weeks depending on household size."
    },
    {
        "product_name": "Attack Detergent 1kg",
        "brand": "Attack",
        "category": "Household & Cleaning",
        "subcategory": "Laundry",
        "unit_price_thb": 109,
        "description": "Laundry detergent powder, 1 kilogram bag, for washing clothes in a washing machine or by hand. Dissolves in water to clean and remove stains from fabric. Almost always purchased together with fabric softener. Commonly bought alongside bleach for white clothes. Household laundry essential, replaced every 2-4 weeks. Used for all types of clothing and linens."
    },
    {
        "product_name": "Comfort Softener 1L",
        "brand": "Comfort",
        "category": "Household & Cleaning",
        "subcategory": "Laundry",
        "unit_price_thb": 69,
        "description": "Fabric softener liquid, 1 liter bottle, added to the rinse cycle of laundry to make clothes soft, reduce static, and add a pleasant fragrance. Almost always purchased together with laundry detergent. Sometimes bought with bleach. Household laundry essential. Poured into the softener compartment of the washing machine. Makes clothes feel softer and smell fresh."
    },
    {
        "product_name": "Ajax Floor Cleaner 1L",
        "brand": "Ajax",
        "category": "Household & Cleaning",
        "subcategory": "Floor Cleaning",
        "unit_price_thb": 49,
        "description": "Floor cleaning liquid, 1 liter bottle, dilute in water and mop floors. Cleans tile, wood, and laminate floors, removes dirt and grime, leaves a fresh scent. Commonly purchased with rubber gloves, mop refills, and bleach. Used for weekly or bi-weekly house cleaning. Pour a capful into a bucket of water, mop, no rinsing needed."
    },
    {
        "product_name": "Scotch-Brite Sponge (3 pcs)",
        "brand": "Scotch-Brite",
        "category": "Household & Cleaning",
        "subcategory": "Kitchen Cleaning",
        "unit_price_thb": 19,
        "description": "Kitchen sponges, pack of 3, dual-sided with a soft sponge side and a rough scrubbing side. Used with dish soap for washing dishes, pots, pans, and cleaning kitchen surfaces. Commonly purchased together with dish soap, paper towels, and trash bags. Consumable, should be replaced every 1-2 weeks for hygiene. Essential kitchen cleaning tool."
    },
    {
        "product_name": "Trash Bags 30L (20 pcs)",
        "brand": "Generic",
        "category": "Household & Cleaning",
        "subcategory": "Waste Management",
        "unit_price_thb": 35,
        "description": "Plastic trash bags, 30 liter capacity, pack of 20, black or colored garbage bags for lining trash cans. Used in kitchen, bathroom, and bedroom waste bins. Commonly purchased with toilet paper, paper towels, air freshener, and other household consumables. Essential household item, replaced regularly. Tie and dispose when full."
    },
    {
        "product_name": "Scott Paper Towels (2 rolls)",
        "brand": "Scott",
        "category": "Household & Cleaning",
        "subcategory": "Paper Product",
        "unit_price_thb": 45,
        "description": "Paper towel rolls, pack of 2, absorbent disposable paper sheets for wiping kitchen surfaces, cleaning spills, drying hands, and general kitchen cleaning. Commonly purchased with dish soap, sponges, glass cleaner, and trash bags. Kitchen essential, mounted on a holder or placed on the counter. Used daily for cooking cleanup and hand drying."
    },
    {
        "product_name": "Scott Toilet Paper (6 rolls)",
        "brand": "Scott",
        "category": "Household & Cleaning",
        "subcategory": "Paper Product",
        "unit_price_thb": 79,
        "description": "Toilet paper, 6 rolls bundled, soft bathroom tissue for personal hygiene. Essential bathroom consumable used daily by all household members. Commonly purchased with trash bags, air freshener, and other bathroom supplies. Bulk purchase item, stored in the bathroom. Replaced frequently, one of the most regular household purchases."
    },
    {
        "product_name": "Windex Glass Cleaner 500ml",
        "brand": "Windex",
        "category": "Household & Cleaning",
        "subcategory": "Surface Cleaning",
        "unit_price_thb": 45,
        "description": "Glass and surface cleaner, 500ml spray bottle, for cleaning windows, mirrors, glass tables, and shiny surfaces. Spray on surface, wipe with paper towel or cloth for a streak-free shine. Commonly purchased with paper towels, rubber gloves, and other cleaning supplies. Used during weekly house cleaning. Leaves surfaces clear and sparkling."
    },
    {
        "product_name": "Haiter Bleach 1L",
        "brand": "Haiter",
        "category": "Household & Cleaning",
        "subcategory": "Disinfectant",
        "unit_price_thb": 32,
        "description": "Liquid bleach, 1 liter bottle, strong chlorine-based disinfectant and whitener. Used for whitening clothes in laundry, disinfecting bathroom surfaces, cleaning toilets, and removing mold. Commonly purchased with laundry detergent, fabric softener, rubber gloves, and floor cleaner. Harsh chemical, requires rubber gloves for handling. Powerful cleaning agent for deep cleaning."
    },
    {
        "product_name": "Broom",
        "brand": "Generic",
        "category": "Household & Cleaning",
        "subcategory": "Floor Cleaning",
        "unit_price_thb": 69,
        "description": "Floor broom, long handle with bristle head, for sweeping dirt, dust, and debris from floors. Used daily for quick floor cleaning before mopping. Almost always purchased together with a dust pan. Commonly bought with floor cleaner and mop refills as part of a cleaning supply set. Durable, lasts months to years. Essential household cleaning tool."
    },
    {
        "product_name": "Dust Pan",
        "brand": "Generic",
        "category": "Household & Cleaning",
        "subcategory": "Floor Cleaning",
        "unit_price_thb": 39,
        "description": "Dust pan, flat scoop with handle for collecting swept dirt and debris from the floor. Used together with a broom to sweep up dust piles. Almost always purchased together with a broom as a matching set. Basic household cleaning tool. Durable plastic or metal construction. One-time purchase that lasts years."
    },
    {
        "product_name": "Glade Air Freshener",
        "brand": "Glade",
        "category": "Household & Cleaning",
        "subcategory": "Air Care",
        "unit_price_thb": 55,
        "description": "Air freshener spray, aerosol can, releases pleasant fragrance to mask or eliminate odors in rooms. Used in bathrooms, bedrooms, living rooms, and cars. Commonly purchased with toilet paper, trash bags, and other bathroom or household supplies. Quick spray for instant freshness. Various scent options like lavender, citrus, and floral."
    },
    {
        "product_name": "Rubber Gloves",
        "brand": "Generic",
        "category": "Household & Cleaning",
        "subcategory": "Protective Gear",
        "unit_price_thb": 25,
        "description": "Rubber cleaning gloves, pair, waterproof protective gloves for household cleaning tasks. Protects hands from chemicals, hot water, and grime when washing dishes, scrubbing floors, using bleach, or cleaning bathrooms. Commonly purchased with floor cleaner, bleach, dish soap, and sponges. Reusable, wash and dry after each use. Essential for chemical handling."
    },
    {
        "product_name": "Spin Mop Refill",
        "brand": "Generic",
        "category": "Household & Cleaning",
        "subcategory": "Floor Cleaning",
        "unit_price_thb": 49,
        "description": "Replacement mop head for spin mop systems, microfiber round pad that attaches to the mop handle. Used with floor cleaner and water for mopping all types of floors. Commonly purchased with floor cleaner, rubber gloves, and broom. Consumable replacement part, should be replaced when fibers wear out or become stained. Machine washable for extended life."
    },

    # ═══ Electronics & Accessories ═══
    {
        "product_name": "USB-C Cable 1m",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Cable",
        "unit_price_thb": 79,
        "description": "USB Type-C charging and data cable, 1 meter length, for charging smartphones, tablets, laptops, and transferring data. Universal connector used by most modern Android phones and laptops. Commonly purchased with power banks, phone cases, and other mobile accessories. Essential accessory for device charging. Replacement item when cables wear out or get lost."
    },
    {
        "product_name": "Phone Case Silicone",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Phone Accessory",
        "unit_price_thb": 129,
        "description": "Silicone protective case for smartphone, flexible soft material that absorbs impact and protects the phone from drops, scratches, and bumps. Almost always purchased together with a screen protector as a phone protection set. Commonly bought when getting a new phone or replacing a worn case. Various colors available. Adds grip and style to the phone."
    },
    {
        "product_name": "Screen Protector Film",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Phone Accessory",
        "unit_price_thb": 59,
        "description": "Tempered glass screen protector for smartphone, thin transparent film applied to the phone screen to prevent scratches, cracks, and fingerprint smudges. Almost always purchased together with a phone case as a phone protection set. Applied once, replaced if cracked or damaged. Clear, does not affect touch sensitivity or display quality."
    },
    {
        "product_name": "Remax Earbuds",
        "brand": "Remax",
        "category": "Electronics & Accessories",
        "subcategory": "Audio",
        "unit_price_thb": 259,
        "description": "Wired or wireless earbuds, compact in-ear headphones for listening to music, podcasts, making phone calls, and watching videos. Used with smartphones, tablets, and laptops. Commonly purchased with phone cases, USB cables, and power banks as part of a mobile accessories shopping trip. Portable, comes with a carrying case. Personal audio device used daily for commuting and exercise."
    },
    {
        "product_name": "Anker Power Bank 10000mAh",
        "brand": "Anker",
        "category": "Electronics & Accessories",
        "subcategory": "Charging",
        "unit_price_thb": 459,
        "description": "Portable charger battery bank, 10000mAh capacity, charges smartphones 2-3 times on a single charge. Used when traveling, commuting, or away from power outlets. Commonly purchased with USB-C cables and other mobile accessories. Essential travel and daily carry item. Rechargeable via USB-C, compact enough to fit in a bag or pocket."
    },
    {
        "product_name": "Energizer AA (4 pack)",
        "brand": "Energizer",
        "category": "Electronics & Accessories",
        "subcategory": "Battery",
        "unit_price_thb": 55,
        "description": "AA alkaline batteries, pack of 4, standard cylindrical batteries for remote controls, wall clocks, toys, flashlights, and wireless devices. Almost always purchased together with AAA batteries as households typically need both sizes. Common replacement purchase when devices stop working. Shelf-stable, long storage life. Universal battery size."
    },
    {
        "product_name": "Energizer AAA (4 pack)",
        "brand": "Energizer",
        "category": "Electronics & Accessories",
        "subcategory": "Battery",
        "unit_price_thb": 55,
        "description": "AAA alkaline batteries, pack of 4, smaller cylindrical batteries for remote controls, wireless keyboards, wireless mice, small toys, and compact devices. Almost always purchased together with AA batteries. Smaller than AA but used in many household devices. Common replacement purchase. Shelf-stable, long storage life."
    },
    {
        "product_name": "Mouse Pad",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Computer Accessory",
        "unit_price_thb": 59,
        "description": "Mouse pad, flat rectangular pad with smooth surface for using a computer mouse. Provides a consistent tracking surface and protects the desk from scratches. Almost always purchased together with a wireless mouse. Commonly bought as part of a desk setup with a laptop stand and desk lamp. One-time purchase, rubber base prevents sliding."
    },
    {
        "product_name": "Logitech Wireless Mouse",
        "brand": "Logitech",
        "category": "Electronics & Accessories",
        "subcategory": "Computer Accessory",
        "unit_price_thb": 349,
        "description": "Wireless computer mouse, connects via USB receiver or Bluetooth, optical sensor for precise cursor control. Used with laptops and desktop computers for everyday computing, office work, and browsing. Almost always purchased together with a mouse pad. Commonly bought with desk accessories like laptop stands and desk lamps. Ergonomic design, battery or rechargeable powered."
    },
    {
        "product_name": "SanDisk USB 32GB",
        "brand": "SanDisk",
        "category": "Electronics & Accessories",
        "subcategory": "Storage",
        "unit_price_thb": 159,
        "description": "USB flash drive, 32 gigabyte storage capacity, compact portable data storage device. Used for transferring files between computers, backing up documents, storing photos, and sharing data. Commonly purchased with USB cables and other computer accessories. Plug into USB port, drag and drop files. Small enough to attach to a keychain. One-time purchase, reusable."
    },
    {
        "product_name": "HDMI Cable 2m",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Cable",
        "unit_price_thb": 129,
        "description": "HDMI cable, 2 meter length, for connecting laptops, computers, gaming consoles, and streaming devices to TVs and monitors. Transmits high-definition video and audio through a single cable. Commonly purchased with cable organizers and other AV accessories. Essential for home entertainment setup and office presentations. One-time purchase, durable."
    },
    {
        "product_name": "Laptop Stand Adjustable",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Ergonomic Accessory",
        "unit_price_thb": 490,
        "description": "Adjustable laptop stand, elevates laptop screen to eye level for ergonomic posture while working. Foldable aluminum or plastic construction. Commonly purchased together with a desk lamp, wireless mouse, and mouse pad as part of a home office or desk setup. Improves airflow under the laptop for cooling. One-time purchase, adjustable height and angle."
    },
    {
        "product_name": "Webcam Cover",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Privacy Accessory",
        "unit_price_thb": 29,
        "description": "Thin sliding webcam cover, small plastic clip that attaches over a laptop camera for privacy. Slide open when using video calls, slide closed when not in use to prevent unauthorized camera access. Commonly purchased with laptop stands and desk accessories. Tiny, lightweight, does not interfere with laptop closing. Privacy and security accessory."
    },
    {
        "product_name": "Cable Organizer Box",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Organization",
        "unit_price_thb": 79,
        "description": "Cable management box, rectangular container with slots for hiding and organizing power strips, charging cables, and adapters. Keeps desk and floor area tidy by concealing messy cable bundles. Commonly purchased with HDMI cables, USB cables, and desk accessories. One-time purchase for home office organization. Various sizes available."
    },
    {
        "product_name": "LED Desk Lamp USB",
        "brand": "Generic",
        "category": "Electronics & Accessories",
        "subcategory": "Lighting",
        "unit_price_thb": 289,
        "description": "LED desk lamp powered by USB, adjustable brightness and color temperature. Provides focused lighting for reading, studying, and working at a desk. Commonly purchased together with a laptop stand, wireless mouse, and mouse pad as part of a home office desk setup. Low energy consumption, does not generate heat. Adjustable arm and head for directing light."
    },
]

df = pd.DataFrame(product_descriptions)

# Add price tier
df["price_tier"] = df["unit_price_thb"].apply(
    lambda x: "budget" if x < 30 else ("mid" if x < 100 else "premium"))

# Reorder columns
df = df[["product_name", "brand", "category", "subcategory", "unit_price_thb",
         "price_tier", "description"]]

output_path = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "product_catalog_with_descriptions.xlsx")

df.to_excel(output_path, index=False, engine="openpyxl")

# Format
wb = load_workbook(output_path)
ws = wb.active
hf = Font(bold=True, color="FFFFFF", name="Arial", size=11)
hfill = PatternFill("solid", fgColor="1B3A5C")
df_font = Font(name="Arial", size=10)
thin = Border(
    left=Side(style="thin", color="CCCCCC"), right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"), bottom=Side(style="thin", color="CCCCCC"))

for col in ws.iter_cols(min_row=1, max_row=1):
    for cell in col:
        cell.font = hf
        cell.fill = hfill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin

for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
    for cell in row:
        cell.font = df_font
        cell.border = thin
        if cell.column == 7:  # description column
            cell.alignment = Alignment(wrap_text=True, vertical="top")

ws.column_dimensions["A"].width = 32
ws.column_dimensions["B"].width = 14
ws.column_dimensions["C"].width = 24
ws.column_dimensions["D"].width = 22
ws.column_dimensions["E"].width = 14
ws.column_dimensions["F"].width = 12
ws.column_dimensions["G"].width = 80
ws.auto_filter.ref = ws.dimensions
ws.freeze_panes = "A2"

wb.save(output_path)

print(f"Saved: {output_path}")
print(f"Products: {len(df)}")
print(f"Categories: {df['category'].nunique()}")
print(f"Avg description length: {df['description'].str.len().mean():.0f} chars")
print(f"\nSample descriptions:")
for _, row in df.head(3).iterrows():
    print(f"\n  {row['product_name']}:")
    print(f"  {row['description'][:120]}...")
