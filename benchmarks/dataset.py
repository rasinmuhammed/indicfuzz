"""
Evaluation pairs for Indic name matching.

WHAT THIS IS AND IS NOT
    This is a hand-curated development set, not a gold-standard benchmark.
    It was written by inspection of naming conventions, not sampled from real
    records, and the algorithm was tuned against it, so the numbers it
    produces are optimistic about held-out data by an unknown margin.

    Its job is regression detection and relative comparison against baselines
    on identical pairs, both of which it does honestly. Absolute figures
    should not be quoted as accuracy claims.

    The real benchmark is derived from Aksharantar (26M transliteration pairs,
    with AK-NEI/AK-NEF named-entity splits): two romanizations of one native
    string are a positive, and two different native strings whose
    romanizations collide are a hard negative. That work is not done here.
    See benchmarks/README.md.

PAIR CATEGORIES
    Positives follow the discrepancy taxonomy from the project's strategy
    document: vowel variance, initial expansion, token permutation, phonetic
    shift, and script collapse.

    Negatives are deliberately hard: names that a character-level matcher
    scores highly but that belong to different people. Random name pairs make
    any matcher look good and would make this set useless.
"""

# (name_a, name_b, category)
POSITIVES: list[tuple[str, str, str]] = [
    # --- The palatal nasal: no standard romanization exists ---
    ("Kunhabdulla", "Kunjabdulla", "phonetic_shift"),
    ("Kunhimohammed", "Kunjimuhammad", "phonetic_shift"),
    ("Kunhali", "Kunyali", "phonetic_shift"),
    ("Panjikaran", "Panhikaran", "phonetic_shift"),

    # --- Vowel variance: length is not reliably romanized ---
    ("Deepak", "Dipak", "vowel_variance"),
    ("Reena", "Rina", "vowel_variance"),
    ("Moosa", "Musa", "vowel_variance"),
    ("Sreekumar", "Srikumar", "vowel_variance"),
    ("Jaleel", "Jalil", "vowel_variance"),
    ("Rasheed", "Rashid", "vowel_variance"),
    ("Hameed", "Hamid", "vowel_variance"),
    ("Naseema", "Nasima", "vowel_variance"),
    ("Kareem", "Karim", "vowel_variance"),
    ("Basheer", "Bashir", "vowel_variance"),
    ("Sudheer", "Sudhir", "vowel_variance"),
    ("Praveen", "Pravin", "vowel_variance"),
    ("Naveen", "Navin", "vowel_variance"),
    ("Suneetha", "Sunita", "vowel_variance"),
    ("Geetha", "Gita", "vowel_variance"),
    ("Radhika", "Radheeka", "vowel_variance"),

    # --- Phonetic shift: consonant spelling conventions diverge ---
    ("Choudhary", "Chowdhury", "phonetic_shift"),
    ("Chaudhari", "Chowdary", "phonetic_shift"),
    ("Lakshmi", "Laxmi", "phonetic_shift"),
    ("Lakshman", "Laxman", "phonetic_shift"),
    ("Kozhikode", "Kolikode", "phonetic_shift"),
    ("Thrissur", "Trichur", "phonetic_shift"),
    ("Vijayan", "Bijoyan", "phonetic_shift"),
    ("Vasudevan", "Basudevan", "phonetic_shift"),
    ("Irfan", "Irphan", "phonetic_shift"),
    ("Faisal", "Phaisal", "phonetic_shift"),
    ("Riaz", "Riyaj", "phonetic_shift"),
    ("Zahir", "Jahir", "phonetic_shift"),
    ("Ishaq", "Ishak", "phonetic_shift"),
    ("Qadir", "Kadir", "phonetic_shift"),
    ("Waseem", "Vaseem", "phonetic_shift"),
    ("Anwar", "Anver", "phonetic_shift"),
    ("Shashi", "Sasi", "phonetic_shift"),
    ("Santhosh", "Santosh", "phonetic_shift"),
    ("Ganesh", "Ganesan", "phonetic_shift"),
    ("Krishnan", "Krishna", "phonetic_shift"),
    ("Balakrishnan", "Balakrishna", "phonetic_shift"),
    ("Sudhakaran", "Sudhakar", "phonetic_shift"),
    ("Gopalakrishnan", "Gopalkrishnan", "phonetic_shift"),
    ("Ramakrishnan", "Ramkrishnan", "phonetic_shift"),
    ("Aboobacker", "Abubakar", "phonetic_shift"),
    ("Pokker", "Pocker", "phonetic_shift"),
    ("Ummer", "Umar", "phonetic_shift"),
    ("Nehha", "Neha", "phonetic_shift"),
    ("Sundar", "Sunder", "phonetic_shift"),
    ("Venkataraman", "Venkatramanan", "phonetic_shift"),
    ("Thankappan", "Thangappan", "phonetic_shift"),
    ("Padmanabhan", "Padmanaban", "phonetic_shift"),
    ("Bhaskaran", "Baskaran", "phonetic_shift"),
    ("Sivadasan", "Shivadasan", "phonetic_shift"),
    ("Rajagopal", "Rajgopal", "phonetic_shift"),

    # --- Curated name variants: convention, not phonetics ---
    ("Mohammed Rasheed", "Muhammad Rashid", "name_variant"),
    ("Fathima Beevi", "Fatima Bibi", "name_variant"),
    ("Yousuf", "Yusuf", "name_variant"),
    ("Sulaiman", "Suleiman", "name_variant"),
    ("Khadeeja", "Khadija", "name_variant"),
    ("Ayesha", "Aisha", "name_variant"),
    ("Usman", "Osman", "name_variant"),
    ("Ibrahim", "Ebrahim", "name_variant"),
    ("Ismail", "Ismayil", "name_variant"),

    # --- Abbreviation expansion ---
    ("Mohd. Rasheed", "Mohammed Rasheed", "abbreviation"),
    ("Md Iqbal", "Mohammed Iqbal", "abbreviation"),
    ("Muhd Ashraf", "Muhammad Ashraf", "abbreviation"),

    # --- Initial expansion ---
    ("S. Ravi", "Sundar Ravi", "initial_expansion"),
    ("K. Muhammed", "Kunhabdulla Muhammed", "initial_expansion"),
    ("P. Rajesh", "Pradeep Rajesh", "initial_expansion"),
    ("A. K. Antony", "Arackaparambil Kurien Antony", "initial_expansion"),
    ("V. Sasi", "Velayudhan Sasi", "initial_expansion"),

    # --- Token permutation ---
    ("Kumar S.", "S. Kumar", "token_permutation"),
    ("Rajesh Kumar", "Kumar Rajesh", "token_permutation"),
    ("Nair Gopalan", "Gopalan Nair", "token_permutation"),
    ("Muhammed Ali K P", "K P Muhammed Ali", "token_permutation"),
    ("Sharma Ram Kumar", "Ram Kumar Sharma", "token_permutation"),

    # --- Honorifics and relational particles ---
    ("Haji Abdul Rahman", "Abdul Rahman", "honorific"),
    ("Shri Rajesh Kumar", "Rajesh Kumar", "honorific"),
    ("Dr. Priya Menon", "Priya Menon", "honorific"),
    ("Mohammed bin Rashid", "Mohammed Rashid", "honorific"),
    ("Smt. Lakshmi Devi", "Lakshmi Devi", "honorific"),
    ("Abdulla Musaliar", "Abdulla", "honorific"),

    # --- Script collapse: native vs romanized ---
    ("കുഞ്ഞബ്ദുള്ള", "Kunhabdulla", "script_collapse"),
    ("രാജേഷ്", "Rajesh", "script_collapse"),
    ("ലക്ഷ്മി", "Lakshmi", "script_collapse"),
    ("गोपाल", "Gopal", "script_collapse"),
    ("राजेश कुमार", "Rajesh Kumar", "script_collapse"),
    ("सुरेश", "Suresh", "script_collapse"),
    ("കോഴിക്കോട്", "Kozhikode", "script_collapse"),
    ("അബ്ദുള്ള", "Abdulla", "script_collapse"),
    ("മുഹമ്മദ്", "Muhammed", "script_collapse"),
    ("ಗಣೇಶ್", "Ganesh", "script_collapse"),
    ("రమేష్", "Ramesh", "script_collapse"),
    ("রাজেশ", "Rajesh", "script_collapse"),

    # --- Multi-token realistic records ---
    ("Aboobacker Kunhi", "Abubakkar Kunji", "phonetic_shift"),
    ("Pathumma Beevi", "Fathumma Bivi", "phonetic_shift"),
    ("Sreedharan Nair", "Sridharan Nayar", "phonetic_shift"),
    ("Kunhikannan", "Kunjikannan", "phonetic_shift"),
]

NEGATIVES: list[tuple[str, str, str]] = [
    # --- One-consonant-apart given names. The hardest class. ---
    ("Rajesh", "Ramesh", "near_miss"),
    ("Rajesh", "Suresh", "near_miss"),
    ("Ramesh", "Ganesh", "near_miss"),
    ("Suresh", "Naresh", "near_miss"),
    ("Mahesh", "Mukesh", "near_miss"),
    ("Anil", "Sunil", "near_miss"),
    ("Anil", "Akhil", "near_miss"),
    ("Amit", "Sumit", "near_miss"),
    ("Ajay", "Vijay", "near_miss"),
    ("Arun", "Varun", "near_miss"),
    ("Naveen", "Praveen", "near_miss"),
    ("Manoj", "Mahesh", "near_miss"),
    ("Vinod", "Vinay", "near_miss"),
    ("Ashok", "Alok", "near_miss"),
    ("Sanjay", "Sanjeev", "near_miss"),
    ("Rakesh", "Rajesh", "near_miss"),
    ("Dinesh", "Dinkar", "near_miss"),
    ("Prakash", "Praveen", "near_miss"),
    ("Santhosh", "Sandeep", "near_miss"),
    ("Girish", "Harish", "near_miss"),
    ("Jayan", "Jayesh", "near_miss"),
    ("Biju", "Binu", "near_miss"),
    ("Shiju", "Shibu", "near_miss"),
    ("Anoop", "Anand", "near_miss"),
    ("Sabu", "Saju", "near_miss"),
    ("Jose", "Josh", "near_miss"),
    ("Thomas", "Thampi", "near_miss"),
    ("Raju", "Ravi", "near_miss"),
    ("Mani", "Muni", "near_miss"),
    ("Babu", "Bebi", "near_miss"),

    # --- Female given names, same shape ---
    ("Priya", "Pooja", "near_miss"),
    ("Nisha", "Neetu", "near_miss"),
    ("Rekha", "Radha", "near_miss"),
    ("Sneha", "Sneja", "near_miss"),
    ("Latha", "Litha", "near_miss"),
    ("Bindu", "Bhanu", "near_miss"),
    ("Meera", "Maya", "near_miss"),
    ("Anitha", "Ambika", "near_miss"),
    ("Suma", "Seema", "near_miss"),
    ("Deepa", "Divya", "near_miss"),
    ("Shobha", "Shanti", "near_miss"),
    ("Usha", "Asha", "near_miss"),
    ("Kavya", "Kavitha", "near_miss"),
    ("Remya", "Ramya", "near_miss"),
    ("Sindhu", "Sandhya", "near_miss"),

    # --- Muslim given names, same shape ---
    ("Rahman", "Rahim", "near_miss"),
    ("Salim", "Saleel", "near_miss"),
    ("Nazeer", "Nazeem", "near_miss"),
    ("Shameer", "Shameem", "near_miss"),
    ("Jabbar", "Jaffar", "near_miss"),
    ("Hameed", "Haleem", "near_miss"),
    ("Rafeeq", "Rasheed", "near_miss"),
    ("Siddique", "Shafeeq", "near_miss"),
    ("Noushad", "Nowfal", "near_miss"),
    ("Yaseen", "Yahya", "near_miss"),
    ("Ashraf", "Asharaf Ali", "near_miss"),
    ("Kunhamed", "Kunhalavi", "near_miss"),

    # --- Gendered pairs sharing a stem: different people ---
    ("Deepa", "Deepak", "gender_pair"),
    ("Kumar", "Kumari", "gender_pair"),
    ("Shyam", "Shyamala", "gender_pair"),
    ("Nithin", "Nithya"," gender_pair"),
    ("Sarath", "Saritha", "gender_pair"),
    ("Ganesh", "Ganga", "gender_pair"),
    ("Anand", "Ananya", "gender_pair"),
    ("Harish", "Harsha", "gender_pair"),

    # --- Surname vs given name collisions ---
    ("Nair Rajesh", "Nair Ramesh", "near_miss"),
    ("Rajesh Kumar", "Rajesh Kumaran Nair", "near_miss"),
    ("Ravi Shankar", "Ravi Sharma", "near_miss"),
    ("Suresh Menon", "Suresh Nambiar", "near_miss"),
    ("Abdul Rahman", "Abdul Raheem", "near_miss"),
    ("Abdul Kareem", "Abdul Khader", "near_miss"),
    ("Mohammed Ali", "Mohammed Asif", "near_miss"),
    ("Mohammed Salim", "Mohammed Saleem Kutty", "near_miss"),
    ("K. Rajesh", "K. Ramesh", "initial_collision"),
    ("S. Kumar", "S. Kumaran Nair", "initial_collision"),
    ("P. K. Nair", "P. K. Menon", "initial_collision"),
    ("A. Ravi", "B. Ravi", "initial_collision"),

    # --- Different names, similar consonant skeleton ---
    ("Ramanan", "Raman Nair", "near_miss"),
    ("Sivan", "Savitha", "near_miss"),
    ("Madhavan", "Mohanan", "near_miss"),
    ("Balan", "Bilal", "near_miss"),
    ("Chandran", "Chandrika", "near_miss"),
    ("Damodaran", "Devadas", "near_miss"),
    ("Karunakaran", "Kunjiraman", "near_miss"),
    ("Velayudhan", "Vasudevan", "near_miss"),
    ("Narayanan", "Narendran", "near_miss"),
    ("Sasidharan", "Sudhakaran", "near_miss"),

    # --- Cross-script negatives ---
    ("രാജേഷ്", "Ramesh", "script_collapse"),
    ("കുഞ്ഞബ്ദുള്ള", "Abdulla", "script_collapse"),
    ("गोपाल", "Gopinath", "script_collapse"),
    ("सुरेश", "Naresh", "script_collapse"),
    ("ലക്ഷ്മി", "Lakshman", "script_collapse"),

    # --- Unrelated names, as a sanity floor ---
    ("Rajesh Kumar", "Fathima Beevi", "unrelated"),
    ("Kunhabdulla", "Venkataraman", "unrelated"),
    ("Lakshmi", "Abubakar", "unrelated"),
    ("Priya Menon", "Mohammed Iqbal", "unrelated"),
    ("Gopalan Nair", "Sulaiman Haji", "unrelated"),
]


def all_pairs() -> list[tuple[str, str, int, str]]:
    """Return every pair as (name_a, name_b, label, category)."""
    rows = [(a, b, 1, c.strip()) for a, b, c in POSITIVES]
    rows += [(a, b, 0, c.strip()) for a, b, c in NEGATIVES]
    return rows
