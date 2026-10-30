with open('data/processed/f1_catalyst_training_data.csv', 'r', encoding='utf-8') as f:
    text = f.read()
    print("Double quote count:", text.count('"'))
    print("Single quote count:", text.count("'"))
    print("Backslash count:", text.count("\\"))
