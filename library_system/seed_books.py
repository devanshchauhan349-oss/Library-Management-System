# seed_books.py — Run once to populate the database with books
# Usage: python seed_books.py

import os, sys
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import create_app, db
from backend.models.book import Book, Category

app = create_app('development')

CATEGORIES = [
    "Fiction", "Science Fiction", "Mystery & Thriller", "Biography",
    "History", "Science", "Philosophy", "Self-Help",
    "Technology", "Children", "Romance", "Fantasy"
]

BOOKS = [
    # Fiction
    ("9780061096525", "To Kill a Mockingbird",         "Harper Lee",             "HarperCollins",       "Fiction",            1960, "https://covers.openlibrary.org/b/isbn/9780061096525-L.jpg", "A novel about racial injustice and moral growth in the American South.",         "classic,race,justice,law",                    281,  4.27, "English"),
    ("9780743273565", "The Great Gatsby",               "F. Scott Fitzgerald",    "Scribner",            "Fiction",            1925, "https://covers.openlibrary.org/b/isbn/9780743273565-L.jpg", "A story of wealth, love and the American Dream in the 1920s.",                   "classic,american dream,wealth",               180,  3.91, "English"),
    ("9780316769174", "The Catcher in the Rye",         "J.D. Salinger",          "Little Brown",        "Fiction",            1951, "https://covers.openlibrary.org/b/isbn/9780316769174-L.jpg", "A story of teenage rebellion and alienation.",                                  "classic,youth,identity",                      277,  3.80, "English"),
    ("9780062316097", "The Alchemist",                  "Paulo Coelho",           "HarperOne",           "Fiction",            1988, "https://covers.openlibrary.org/b/isbn/9780062316097-L.jpg", "A journey of self-discovery and following one's dreams.",                       "philosophy,journey,dream",                    197,  3.86, "English"),
    ("9780679720202", "One Hundred Years of Solitude",  "Gabriel García Márquez", "Vintage",             "Fiction",            1967, "https://covers.openlibrary.org/b/isbn/9780679720201-L.jpg", "The Buendía family across seven generations in the fictional town Macondo.",     "magical realism,family,latin america",        417,  4.07, "English"),
    ("9780374528379", "Madame Bovary",                  "Gustave Flaubert",       "Penguin Books",       "Fiction",            1856, "https://covers.openlibrary.org/b/isbn/9780374528379-L.jpg", "A provincial doctor's wife seeks excitement beyond her ordinary life.",          "classic,romance,french",                      329,  3.65, "English"),
    ("9780140449136", "Crime and Punishment",           "Fyodor Dostoevsky",      "Penguin Classics",    "Fiction",            1866, "https://covers.openlibrary.org/b/isbn/9780140449136-L.jpg", "A young man murders a pawnbroker and struggles with guilt.",                     "russian,crime,psychology",                    545,  4.23, "English"),
    ("9780141439518", "Pride and Prejudice",            "Jane Austen",            "Penguin Classics",    "Fiction",            1813, "https://covers.openlibrary.org/b/isbn/9780141439518-L.jpg", "The romance between Elizabeth Bennet and Mr. Darcy.",                           "classic,romance,england",                     432,  4.28, "English"),
    ("9780060935467", "To the Lighthouse",              "Virginia Woolf",         "Harcourt",            "Fiction",            1927, "https://covers.openlibrary.org/b/isbn/9780060935467-L.jpg", "A family's visit to the Isle of Skye over two decades.",                        "modernist,stream of consciousness",           209,  3.81, "English"),
    ("9780679600015", "Lolita",                         "Vladimir Nabokov",       "Vintage",             "Fiction",            1955, "https://covers.openlibrary.org/b/isbn/9780679600015-L.jpg", "A controversial novel narrated by a man obsessed with a 12-year-old girl.",     "controversial,literary fiction",              336,  3.88, "English"),

    # Science Fiction
    ("9780451524935", "1984",                           "George Orwell",          "Signet Classic",      "Science Fiction",    1949, "https://covers.openlibrary.org/b/isbn/9780451524935-L.jpg", "A dystopian novel about totalitarianism and surveillance.",                      "dystopia,politics,surveillance",              328,  4.17, "English"),
    ("9780062316110", "Brave New World",                "Aldous Huxley",          "HarperPerennial",     "Science Fiction",    1932, "https://covers.openlibrary.org/b/isbn/9780062316110-L.jpg", "A futuristic society built on technological control.",                           "dystopia,future,society",                     311,  3.99, "English"),
    ("9780441013593", "Dune",                           "Frank Herbert",          "Ace Books",           "Science Fiction",    1965, "https://covers.openlibrary.org/b/isbn/9780441013593-L.jpg", "A desert planet, a noble family, and an epic struggle for power.",               "space opera,ecology,politics",                896,  4.25, "English"),
    ("9780345391803", "The Hitchhiker's Guide to Galaxy","Douglas Adams",         "Del Rey",             "Science Fiction",    1979, "https://covers.openlibrary.org/b/isbn/9780345391803-L.jpg", "An ordinary man swept into intergalactic adventures.",                           "comedy,space,adventure",                      224,  4.22, "English"),
    ("9780765326355", "The Way of Kings",               "Brandon Sanderson",      "Tor Books",           "Science Fiction",    2010, "https://covers.openlibrary.org/b/isbn/9780765326355-L.jpg", "An epic fantasy set in a world of storms and ancient magic.",                    "epic fantasy,magic,war",                     1007,  4.64, "English"),
    ("9780553418026", "The Martian",                    "Andy Weir",              "Crown Publishing",    "Science Fiction",    2011, "https://covers.openlibrary.org/b/isbn/9780553418026-L.jpg", "An astronaut stranded on Mars must survive using science.",                      "mars,survival,space",                         369,  4.40, "English"),
    ("9780307887443", "Ready Player One",               "Ernest Cline",           "Crown Publishers",    "Science Fiction",    2011, "https://covers.openlibrary.org/b/isbn/9780307887436-L.jpg", "A teen hunts for an Easter egg in a virtual reality world.",                     "virtual reality,gaming,adventure",            374,  4.00, "English"),
    ("9780441478125", "Foundation",                     "Isaac Asimov",           "Gnome Press",         "Science Fiction",    1951, "https://covers.openlibrary.org/b/isbn/9780441478125-L.jpg", "A mathematician predicts the fall of a galactic empire.",                        "space,empire,future",                         255,  4.17, "English"),
    ("9780765377067", "Ender's Game",                   "Orson Scott Card",       "Tor Books",           "Science Fiction",    1985, "https://covers.openlibrary.org/b/isbn/9780765377067-L.jpg", "A child genius trains to command Earth's military.",                             "military,children,space",                     352,  4.30, "English"),
    ("9780684833392", "Fahrenheit 451",                 "Ray Bradbury",           "Simon & Schuster",    "Science Fiction",    1953, "https://covers.openlibrary.org/b/isbn/9780684833392-L.jpg", "A fireman in a future America where books are outlawed.",                        "dystopia,censorship,books",                   158,  3.97, "English"),

    # Mystery & Thriller
    ("9780062073488", "Gone Girl",                      "Gillian Flynn",          "Crown Publishers",    "Mystery & Thriller", 2012, "https://covers.openlibrary.org/b/isbn/9780062073488-L.jpg", "A wife disappears on her anniversary; her husband is the prime suspect.",        "thriller,marriage,crime",                     422,  3.95, "English"),
    ("9780307454546", "The Girl with the Dragon Tattoo","Stieg Larsson",          "Vintage Crime",       "Mystery & Thriller", 2005, "https://covers.openlibrary.org/b/isbn/9780307454546-L.jpg", "A journalist and hacker investigate a decades-old disappearance.",               "crime,hacking,sweden",                        672,  4.14, "English"),
    ("9780399167065", "Big Little Lies",                "Liane Moriarty",         "Berkley Books",       "Mystery & Thriller", 2014, "https://covers.openlibrary.org/b/isbn/9780399167065-L.jpg", "Three mothers unravel a web of secrets leading to murder.",                      "crime,women,secrets",                         460,  4.05, "English"),
    ("9781250301697", "The Silent Patient",             "Alex Michaelides",       "Celadon Books",       "Mystery & Thriller", 2019, "https://covers.openlibrary.org/b/isbn/9781250301697-L.jpg", "A famous painter shoots her husband and never speaks again.",                    "psychological thriller,silence,art",          336,  4.06, "English"),
    ("9780385340977", "In the Woods",                   "Tana French",            "Viking",              "Mystery & Thriller", 2007, "https://covers.openlibrary.org/b/isbn/9780385340977-L.jpg", "A detective investigates a murder linked to his own forgotten childhood.",       "detective,memory,ireland",                    429,  3.87, "English"),
    ("9780316127264", "The Da Vinci Code",              "Dan Brown",              "Doubleday",           "Mystery & Thriller", 2003, "https://covers.openlibrary.org/b/isbn/9780316127264-L.jpg", "A symbologist unravels a religious conspiracy in Paris.",                        "conspiracy,religion,art",                     689,  3.62, "English"),
    ("9780525536291", "Sharp Objects",                  "Gillian Flynn",          "Crown Publishers",    "Mystery & Thriller", 2006, "https://covers.openlibrary.org/b/isbn/9780525536291-L.jpg", "A journalist returns home to cover a murder and faces her own demons.",          "psychological,family,crime",                  254,  3.86, "English"),
    ("9780062854216", "The Woman in the Window",        "A.J. Finn",              "William Morrow",      "Mystery & Thriller", 2018, "https://covers.openlibrary.org/b/isbn/9780062854216-L.jpg", "An agoraphobic woman witnesses a crime from her window.",                        "thriller,paranoia,crime",                     427,  3.95, "English"),
    ("9780062073502", "And Then There Were None",       "Agatha Christie",        "HarperCollins",       "Mystery & Thriller", 1939, "https://covers.openlibrary.org/b/isbn/9780062073501-L.jpg", "Ten strangers are lured to an island and murdered one by one.",                  "classic mystery,island,murder",               264,  4.26, "English"),
    ("9780062988249", "Where the Crawdads Sing",        "Delia Owens",            "G.P. Putnam's Sons",  "Mystery & Thriller", 2018, "https://covers.openlibrary.org/b/isbn/9780062988249-L.jpg", "A wild girl raised in the marshes of North Carolina is accused of murder.",      "nature,mystery,coming of age",                384,  4.46, "English"),

    # Biography
    ("9781501156700", "Steve Jobs",                     "Walter Isaacson",        "Simon & Schuster",    "Biography",          2011, "https://covers.openlibrary.org/b/isbn/9781501156700-L.jpg", "The authorised biography of Apple's visionary co-founder.",                      "tech,entrepreneur,apple",                     656,  4.17, "English"),
    ("9780307387899", "The Diary of a Young Girl",      "Anne Frank",             "Bantam Books",        "Biography",          1947, "https://covers.openlibrary.org/b/isbn/9780307387899-L.jpg", "A Jewish girl's diary written during the Nazi occupation.",                      "holocaust,war,youth",                         283,  4.18, "English"),
    ("9781476748702", "Long Walk to Freedom",           "Nelson Mandela",         "Back Bay Books",      "Biography",          1994, "https://covers.openlibrary.org/b/isbn/9781476748702-L.jpg", "The autobiography of South Africa's first Black president.",                     "politics,freedom,apartheid",                  656,  4.31, "English"),
    ("9781501139154", "Leonardo da Vinci",              "Walter Isaacson",        "Simon & Schuster",    "Biography",          2017, "https://covers.openlibrary.org/b/isbn/9781501139154-L.jpg", "A biography of the ultimate Renaissance man.",                                  "art,science,renaissance",                     624,  4.20, "English"),
    ("9780807059098", "The Story of My Experiments with Truth","Mahatma Gandhi",  "Beacon Press",        "Biography",          1927, "https://covers.openlibrary.org/b/isbn/9780807059098-L.jpg", "Gandhi's own account of his life and the development of his philosophy.",        "india,philosophy,freedom",                    480,  4.11, "English"),
    ("9780679745587", "Into the Wild",                  "Jon Krakauer",           "Anchor Books",        "Biography",          1996, "https://covers.openlibrary.org/b/isbn/9780679745587-L.jpg", "A young man abandons his possessions to live in Alaskan wilderness.",            "adventure,nature,survival",                   207,  4.06, "English"),
    ("9781594204227", "Unbroken",                       "Laura Hillenbrand",      "Random House",        "Biography",          2010, "https://covers.openlibrary.org/b/isbn/9781594204227-L.jpg", "The survival story of WWII bombardier Louis Zamperini.",                         "war,survival,resilience",                     473,  4.38, "English"),
    ("9780399590504", "Educated",                       "Tara Westover",          "Random House",        "Biography",          2018, "https://covers.openlibrary.org/b/isbn/9780399590504-L.jpg", "A woman raised by survivalists escapes to Cambridge University.",                 "memoir,education,family",                     334,  4.47, "English"),
    ("9780812988406", "Born a Crime",                   "Trevor Noah",            "Spiegel & Grau",      "Biography",          2016, "https://covers.openlibrary.org/b/isbn/9780812988406-L.jpg", "Growing up mixed-race under apartheid in South Africa.",                         "comedy,apartheid,memoir",                     304,  4.49, "English"),
    ("9781594631764", "The Glass Castle",               "Jeannette Walls",        "Scribner",            "Biography",          2005, "https://covers.openlibrary.org/b/isbn/9781594631764-L.jpg", "A memoir about a family living a transient, poverty-stricken life.",             "memoir,family,poverty",                       288,  4.07, "English"),

    # History
    ("9780062316493", "Sapiens",                        "Yuval Noah Harari",      "Harper",              "History",            2011, "https://covers.openlibrary.org/b/isbn/9780062316493-L.jpg", "A brief history of humankind from the Stone Age to the present.",                "anthropology,evolution,civilization",         443,  4.40, "English"),
    ("9780062464316", "Homo Deus",                      "Yuval Noah Harari",      "Harvill Secker",      "History",            2015, "https://covers.openlibrary.org/b/isbn/9780062464316-L.jpg", "A look at the future of humanity and what comes after Sapiens.",                 "future,evolution,technology",                 450,  4.02, "English"),
    ("9780393317046", "Guns Germs and Steel",           "Jared Diamond",          "W. W. Norton",        "History",            1997, "https://covers.openlibrary.org/b/isbn/9780393317046-L.jpg", "Why did some civilisations come to dominate others?",                           "anthropology,geography,civilization",         480,  4.00, "English"),
    ("9781408839997", "The Silk Roads",                 "Peter Frankopan",        "Bloomsbury",          "History",            2015, "https://covers.openlibrary.org/b/isbn/9781408839997-L.jpg", "A new history of the world centred on the trade routes of Central Asia.",        "trade,middle east,ancient history",           636,  4.10, "English"),
    ("9780143034759", "Alexander Hamilton",             "Ron Chernow",            "Penguin Press",       "History",            2004, "https://covers.openlibrary.org/b/isbn/9780143034759-L.jpg", "The definitive biography of America's founding father.",                         "american history,founding fathers",           818,  4.40, "English"),
    ("9780802141323", "The Wretched of the Earth",      "Frantz Fanon",           "Grove Press",         "History",            1961, "https://covers.openlibrary.org/b/isbn/9780802141323-L.jpg", "A psychoanalysis of colonialism and decolonisation.",                            "colonialism,politics,africa",                 316,  4.13, "English"),
    ("9781631492228", "SPQR",                           "Mary Beard",             "Profile Books",       "History",            2015, "https://covers.openlibrary.org/b/isbn/9781631492228-L.jpg", "A history of ancient Rome from the perspective of its people.",                  "roman history,ancient,politics",              606,  3.91, "English"),
    ("9780671728687", "The Rise and Fall of the Third Reich","William L. Shirer", "Simon & Schuster",    "History",            1960, "https://covers.openlibrary.org/b/isbn/9780671728687-L.jpg", "A comprehensive history of Nazi Germany.",                                       "world war 2,nazi,germany",                   1280,  4.37, "English"),
    ("9780060976002", "A People's History of the United States","Howard Zinn",    "HarperCollins",       "History",            1980, "https://covers.openlibrary.org/b/isbn/9780060976002-L.jpg", "American history told from the perspective of ordinary people.",                 "american history,politics,social justice",    688,  4.23, "English"),

    # Science
    ("9780553380163", "A Brief History of Time",        "Stephen Hawking",        "Bantam Books",        "Science",            1988, "https://covers.openlibrary.org/b/isbn/9780553380163-L.jpg", "An overview of cosmology, black holes, and the universe.",                       "physics,cosmology,space",                     212,  4.21, "English"),
    ("9780198788607", "The Selfish Gene",               "Richard Dawkins",        "Oxford University Press","Science",          1976, "https://covers.openlibrary.org/b/isbn/9780198788607-L.jpg", "Evolution explained through the lens of genes.",                                 "biology,evolution,genetics",                  360,  4.11, "English"),
    ("9781400052189", "The Immortal Life of Henrietta Lacks","Rebecca Skloot",    "Crown Publishers",    "Science",            2010, "https://covers.openlibrary.org/b/isbn/9781400052189-L.jpg", "The story of the woman whose cells were taken without consent for research.",    "medical ethics,biology,race",                 381,  4.08, "English"),
    ("9780743216302", "The Double Helix",               "James D. Watson",        "Scribner",            "Science",            1968, "https://covers.openlibrary.org/b/isbn/9780743216302-L.jpg", "The discovery of the structure of DNA.",                                         "biology,DNA,discovery",                      256,  3.96, "English"),
    ("9781476733500", "The Gene",                       "Siddhartha Mukherjee",   "Scribner",            "Science",            2016, "https://covers.openlibrary.org/b/isbn/9781476733500-L.jpg", "An intimate history of the gene.",                                               "genetics,biology,history",                    608,  4.26, "English"),
    ("9780345539434", "Cosmos",                         "Carl Sagan",             "Random House",        "Science",            1980, "https://covers.openlibrary.org/b/isbn/9780345539434-L.jpg", "A journey through the universe and the history of science.",                     "astronomy,space,science",                     365,  4.52, "English"),
    ("9781771642484", "The Hidden Life of Trees",       "Peter Wohlleben",        "Greystone Books",     "Science",            2015, "https://covers.openlibrary.org/b/isbn/9781771642484-L.jpg", "How trees communicate and support each other.",                                  "nature,biology,ecology",                      288,  4.15, "English"),
    ("9780393316049", "Surely You're Joking Mr. Feynman","Richard P. Feynman",    "W. W. Norton",        "Science",            1985, "https://covers.openlibrary.org/b/isbn/9780393316049-L.jpg", "The irreverent adventures of a Nobel Prize-winning physicist.",                  "physics,memoir,humor",                        352,  4.29, "English"),
    ("9780805092998", "The Sixth Extinction",           "Elizabeth Kolbert",      "Henry Holt",          "Science",            2014, "https://covers.openlibrary.org/b/isbn/9780805092998-L.jpg", "An investigation of the current mass extinction caused by humans.",              "ecology,climate change,evolution",            319,  4.10, "English"),
    ("9780393609394", "Astrophysics for People in a Hurry","Neil deGrasse Tyson", "W. W. Norton",        "Science",            2017, "https://covers.openlibrary.org/b/isbn/9780393609394-L.jpg", "A lightning tour of the universe for busy people.",                              "astrophysics,space,science",                  222,  4.17, "English"),

    # Philosophy
    ("9780140449143", "Meditations",                    "Marcus Aurelius",        "Penguin Classics",    "Philosophy",         180,  "https://covers.openlibrary.org/b/isbn/9780140449143-L.jpg", "Personal writings of Roman Emperor Marcus Aurelius on Stoic philosophy.",        "stoicism,roman,ancient",                      254,  4.32, "English"),
    ("9780140441185", "Thus Spoke Zarathustra",         "Friedrich Nietzsche",    "Penguin Classics",    "Philosophy",         1883, "https://covers.openlibrary.org/b/isbn/9780140441185-L.jpg", "Nietzsche's philosophical novel about the prophet Zarathustra.",                 "existentialism,nietzsche,morality",           352,  4.08, "English"),
    ("9780140455113", "The Republic",                   "Plato",                  "Penguin Classics",    "Philosophy",         380,  "https://covers.openlibrary.org/b/isbn/9780140455113-L.jpg", "Plato's dialogue on justice, politics and the ideal state.",                     "ancient,political philosophy,justice",        416,  3.95, "English"),
    ("9780807014271", "Man's Search for Meaning",       "Viktor E. Frankl",       "Beacon Press",        "Philosophy",         1946, "https://covers.openlibrary.org/b/isbn/9780807014271-L.jpg", "A psychiatrist's experience in Nazi concentration camps.",                       "holocaust,existentialism,psychology",         165,  4.36, "English"),
    ("9780374530716", "Sophie's World",                 "Jostein Gaarder",        "Farrar Straus Giroux","Philosophy",         1991, "https://covers.openlibrary.org/b/isbn/9780374530716-L.jpg", "A novel that serves as a history of Western philosophy.",                        "philosophy history,novel,education",          544,  4.19, "English"),
    ("9781599869773", "The Art of War",                 "Sun Tzu",                "Penguin Classics",    "Philosophy",         500,  "https://covers.openlibrary.org/b/isbn/9781599869773-L.jpg", "An ancient Chinese military treatise on strategy.",                              "strategy,military,ancient",                   273,  3.97, "English"),
    ("9780374532505", "Justice",                        "Michael J. Sandel",      "Farrar Straus Giroux","Philosophy",         2009, "https://covers.openlibrary.org/b/isbn/9780374532505-L.jpg", "What's the right thing to do? A guide to moral reasoning.",                      "ethics,political philosophy,justice",         308,  4.10, "English"),
    ("9780374533557", "Thinking Fast and Slow",         "Daniel Kahneman",        "Farrar Straus Giroux","Philosophy",         2011, "https://covers.openlibrary.org/b/isbn/9780374533557-L.jpg", "How two systems of the mind shape our judgements.",                              "psychology,decision making,cognitive bias",   499,  4.18, "English"),
    ("9780140449495", "The Nicomachean Ethics",         "Aristotle",              "Penguin Classics",    "Philosophy",         350,  "https://covers.openlibrary.org/b/isbn/9780140449495-L.jpg", "Aristotle's exploration of virtues and the good life.",                          "ancient,ethics,virtue",                       368,  3.96, "English"),
    ("9780140449235", "Beyond Good and Evil",           "Friedrich Nietzsche",    "Penguin Classics",    "Philosophy",         1886, "https://covers.openlibrary.org/b/isbn/9780140449235-L.jpg", "A critique of past philosophers and call for new values.",                       "nietzsche,morality,power",                    240,  4.08, "English"),

    # Self-Help
    ("9780743269513", "How to Win Friends and Influence People","Dale Carnegie",  "Simon & Schuster",    "Self-Help",          1936, "https://covers.openlibrary.org/b/isbn/9780671027032-L.jpg", "Timeless principles for building relationships and influencing people.",         "communication,relationships,leadership",      291,  4.21, "English"),
    ("9780735211292", "Atomic Habits",                  "James Clear",            "Avery",               "Self-Help",          2018, "https://covers.openlibrary.org/b/isbn/9780735211292-L.jpg", "How tiny changes in behaviour lead to remarkable results.",                      "habits,productivity,self improvement",        319,  4.36, "English"),
    ("9781577314806", "The Power of Now",               "Eckhart Tolle",          "New World Library",   "Self-Help",          1997, "https://covers.openlibrary.org/b/isbn/9781577314806-L.jpg", "A guide to spiritual enlightenment through living in the present.",             "mindfulness,spirituality,meditation",         236,  4.10, "English"),
    ("9781501111105", "Grit",                           "Angela Duckworth",       "Scribner",            "Self-Help",          2016, "https://covers.openlibrary.org/b/isbn/9781501111105-L.jpg", "Why passion and perseverance matter more than talent.",                          "psychology,success,motivation",               333,  3.92, "English"),
    ("9781455586691", "Deep Work",                      "Cal Newport",            "Grand Central Publishing","Self-Help",       2016, "https://covers.openlibrary.org/b/isbn/9781455586691-L.jpg", "Rules for focused success in a distracted world.",                               "productivity,focus,work",                     304,  4.16, "English"),
    ("9780062457714", "The Subtle Art of Not Giving a F*ck","Mark Manson",        "HarperOne",           "Self-Help",          2016, "https://covers.openlibrary.org/b/isbn/9780062457714-L.jpg", "A counterintuitive approach to living a good life.",                             "self improvement,philosophy,humor",           224,  3.93, "English"),
    ("9780345472328", "Mindset",                        "Carol S. Dweck",         "Ballantine Books",    "Self-Help",          2006, "https://covers.openlibrary.org/b/isbn/9780345472328-L.jpg", "The new psychology of success through a growth mindset.",                        "psychology,education,success",                276,  3.98, "English"),
    ("9781476759678", "The 7 Habits of Highly Effective People","Stephen R. Covey","Free Press",         "Self-Help",          1989, "https://covers.openlibrary.org/b/isbn/9781476759678-L.jpg", "Principles of personal and professional effectiveness.",                         "leadership,habits,productivity",              372,  4.12, "English"),
    ("9781585424337", "Think and Grow Rich",            "Napoleon Hill",          "Tarcher/Perigee",     "Self-Help",          1937, "https://covers.openlibrary.org/b/isbn/9781585424337-L.jpg", "Success principles from 500 of the most successful individuals.",                "success,wealth,motivation",                   320,  3.98, "English"),
    ("9780345816023", "12 Rules for Life",              "Jordan B. Peterson",     "Random House Canada", "Self-Help",          2018, "https://covers.openlibrary.org/b/isbn/9780345816023-L.jpg", "An antidote to chaos through ancient wisdom and modern psychology.",             "psychology,philosophy,self improvement",      448,  3.90, "English"),

    # Technology
    ("9780735619678", "The Pragmatic Programmer",       "Andrew Hunt",            "Addison-Wesley",      "Technology",         1999, "https://covers.openlibrary.org/b/isbn/9780135957059-L.jpg", "Timeless advice for modern software developers.",                                "programming,software,career",                 352,  4.37, "English"),
    ("9780262033848", "Introduction to Algorithms",     "Thomas H. Cormen",       "MIT Press",           "Technology",         1990, "https://covers.openlibrary.org/b/isbn/9780262033848-L.jpg", "The standard textbook on computer algorithms.",                                  "algorithms,computer science,programming",    1292,  4.36, "English"),
    ("9781593279288", "Python Crash Course",            "Eric Matthes",           "No Starch Press",     "Technology",         2015, "https://covers.openlibrary.org/b/isbn/9781593279288-L.jpg", "A hands-on introduction to programming with Python.",                            "python,programming,beginner",                 560,  4.32, "English"),
    ("9780132350884", "Clean Code",                     "Robert C. Martin",       "Prentice Hall",       "Technology",         2008, "https://covers.openlibrary.org/b/isbn/9780132350884-L.jpg", "A handbook of agile software craftsmanship.",                                    "programming,software,best practices",         431,  4.32, "English"),
    ("9780262035613", "Deep Learning",                  "Ian Goodfellow",         "MIT Press",           "Technology",         2016, "https://covers.openlibrary.org/b/isbn/9780262035613-L.jpg", "The definitive textbook on deep learning.",                                      "machine learning,AI,neural networks",         800,  4.25, "English"),
    ("9781491903124", "Designing Data-Intensive Applications","Martin Kleppmann", "O'Reilly Media",      "Technology",         2017, "https://covers.openlibrary.org/b/isbn/9781491903124-L.jpg", "The principles of scalable, reliable and maintainable systems.",                 "databases,distributed systems,backend",       611,  4.71, "English"),
    ("9780596517748", "JavaScript: The Good Parts",     "Douglas Crockford",      "O'Reilly Media",      "Technology",         2008, "https://covers.openlibrary.org/b/isbn/9780596517748-L.jpg", "The best features of JavaScript distilled.",                                     "javascript,programming,web",                  172,  3.89, "English"),
    ("9780201896831", "The Art of Computer Programming","Donald E. Knuth",        "Addison-Wesley",      "Technology",         1968, "https://covers.openlibrary.org/b/isbn/9780201896831-L.jpg", "The comprehensive multi-volume treatise on algorithms.",                          "algorithms,computer science,programming",    3168,  4.38, "English"),
    ("9781449355739", "Learning Python",                "Mark Lutz",              "O'Reilly Media",      "Technology",         1999, "https://covers.openlibrary.org/b/isbn/9781449355739-L.jpg", "A comprehensive introduction to the Python programming language.",               "python,programming,reference",               1648,  3.75, "English"),
    ("9780201633610", "Design Patterns",                "Gang of Four",           "Addison-Wesley",      "Technology",         1994, "https://covers.openlibrary.org/b/isbn/9780201633610-L.jpg", "Classic software design patterns for reusable object-oriented software.",        "design patterns,software,OOP",                416,  4.18, "English"),

    # Children
    ("9780064404990", "Charlotte's Web",                "E.B. White",             "HarperCollins",       "Children",           1952, "https://covers.openlibrary.org/b/isbn/9780064404990-L.jpg", "A spider saves her pig friend from slaughter through clever writing.",           "animals,friendship,classic",                  192,  4.19, "English"),
    ("9780590353427", "Harry Potter and the Sorcerer's Stone","J.K. Rowling",     "Scholastic",          "Children",           1997, "https://covers.openlibrary.org/b/isbn/9780590353427-L.jpg", "An orphan boy discovers he is a wizard and joins a school of magic.",            "magic,school,adventure",                      309,  4.47, "English"),
    ("9780007458424", "The Hobbit",                     "J.R.R. Tolkien",         "HarperCollins",       "Children",           1937, "https://covers.openlibrary.org/b/isbn/9780261102217-L.jpg", "A homebody hobbit goes on an unexpected adventure.",                             "fantasy,adventure,dragons",                   366,  4.28, "English"),
    ("9780142410370", "Matilda",                        "Roald Dahl",             "Puffin Books",        "Children",           1988, "https://covers.openlibrary.org/b/isbn/9780142410370-L.jpg", "A gifted girl uses her powers against her horrible parents and headmistress.",   "magic,school,courage",                        240,  4.30, "English"),
    ("9780439023481", "The Hunger Games",               "Suzanne Collins",        "Scholastic Press",    "Children",           2008, "https://covers.openlibrary.org/b/isbn/9780439023481-L.jpg", "A teen must fight to the death in a televised arena.",                           "dystopia,survival,teen",                      374,  4.33, "English"),
    ("9780064471046", "The Lion the Witch and the Wardrobe","C.S. Lewis",         "HarperCollins",       "Children",           1950, "https://covers.openlibrary.org/b/isbn/9780064471046-L.jpg", "Four children discover a magical world inside a wardrobe.",                      "fantasy,magic,good vs evil",                  208,  4.23, "English"),
    ("9780810993136", "Diary of a Wimpy Kid",           "Jeff Kinney",            "Amulet Books",        "Children",           2007, "https://covers.openlibrary.org/b/isbn/9780810993136-L.jpg", "A middle schooler navigates the challenges of school life.",                     "school,humor,diary",                          217,  3.90, "English"),
    ("9780786838653", "Percy Jackson and the Lightning Thief","Rick Riordan",     "Hyperion Books",      "Children",           2005, "https://covers.openlibrary.org/b/isbn/9780786838653-L.jpg", "A boy discovers he is the son of a Greek god.",                                  "mythology,adventure,fantasy",                 377,  4.25, "English"),
    ("9780439064873", "Harry Potter and the Chamber of Secrets","J.K. Rowling",   "Scholastic",          "Children",           1998, "https://covers.openlibrary.org/b/isbn/9780439064873-L.jpg", "Harry's second year at Hogwarts brings a mysterious danger.",                    "magic,school,mystery",                        341,  4.42, "English"),
    ("9780064400558", "Where the Wild Things Are",      "Maurice Sendak",         "HarperCollins",       "Children",           1963, "https://covers.openlibrary.org/b/isbn/9780060254926-L.jpg", "A mischievous boy is sent to his room and imagines a land of wild creatures.",   "imagination,classic,picture book",             48,  4.26, "English"),

    # Romance
    ("9780440212560", "Outlander",                      "Diana Gabaldon",         "Delacorte Press",     "Romance",            1991, "https://covers.openlibrary.org/b/isbn/9780440212560-L.jpg", "A WWII nurse is transported back to 18th-century Scotland.",                     "time travel,historical romance,scotland",     850,  4.26, "English"),
    ("9780670026609", "Me Before You",                  "Jojo Moyes",             "Pamela Dorman Books", "Romance",            2012, "https://covers.openlibrary.org/b/isbn/9780670026609-L.jpg", "A small-town girl becomes the caretaker of a paralyzed man.",                    "love,disability,tearjerker",                  369,  4.26, "English"),
    ("9780446605236", "The Notebook",                   "Nicholas Sparks",        "Warner Books",        "Romance",            1996, "https://covers.openlibrary.org/b/isbn/9780446605236-L.jpg", "A poor and passionate young man falls for a rich girl in 1940s America.",        "love,memory,aging",                           214,  4.10, "English"),
    ("9780446608954", "A Walk to Remember",             "Nicholas Sparks",        "Warner Books",        "Romance",            1999, "https://covers.openlibrary.org/b/isbn/9780446608954-L.jpg", "Two teenagers fall in love despite very different backgrounds.",                  "love,teen,faith",                             240,  4.17, "English"),
    ("9780525478812", "The Fault in Our Stars",         "John Green",             "Dutton Books",        "Romance",            2012, "https://covers.openlibrary.org/b/isbn/9780525478812-L.jpg", "Two teens with cancer fall in love.",                                            "teen,cancer,love",                            313,  4.13, "English"),
    ("9781501110368", "It Ends with Us",                "Colleen Hoover",          "Atria Books",         "Romance",            2016, "https://covers.openlibrary.org/b/isbn/9781501110368-L.jpg", "A girl falls for a neurosurgeon while confronting her past.",                    "domestic abuse,love,courage",                 384,  4.43, "English"),
    ("9780062439598", "The Hating Game",                "Sally Thorne",           "William Morrow",      "Romance",            2016, "https://covers.openlibrary.org/b/isbn/9780062439598-L.jpg", "Two executive assistants compete and then fall for each other.",                 "workplace,enemies to lovers,comedy",          384,  3.96, "English"),
    ("9781250012579", "Eleanor & Park",                 "Rainbow Rowell",         "St. Martin's Griffin","Romance",            2013, "https://covers.openlibrary.org/b/isbn/9781250012579-L.jpg", "Two misfit teens fall in love over comic books and mix tapes.",                  "teen,first love,1980s",                       328,  4.08, "English"),
    ("9781476712048", "Beautiful Disaster",             "Jamie McGuire",          "Atria Books",         "Romance",            2011, "https://covers.openlibrary.org/b/isbn/9781476712048-L.jpg", "A good girl falls for a bad boy fighter.",                                       "college,bad boy,drama",                       432,  3.85, "English"),
    ("9780525423270", "Anna and the French Kiss",       "Stephanie Perkins",      "Dutton Books",        "Romance",            2010, "https://covers.openlibrary.org/b/isbn/9780525423270-L.jpg", "An American girl sent to school in Paris falls for a charming boy.",             "paris,teen,first love",                       372,  4.05, "English"),

    # Fantasy
    ("9780618346257", "The Fellowship of the Ring",     "J.R.R. Tolkien",         "Houghton Mifflin",    "Fantasy",            1954, "https://covers.openlibrary.org/b/isbn/9780618346257-L.jpg", "A hobbit embarks on a quest to destroy a powerful ring.",                        "epic fantasy,quest,adventure",                479,  4.36, "English"),
    ("9780553381689", "A Game of Thrones",              "George R.R. Martin",     "Bantam Books",        "Fantasy",            1996, "https://covers.openlibrary.org/b/isbn/9780553381689-L.jpg", "Noble families vie for control of the Iron Throne.",                             "epic fantasy,politics,war",                   835,  4.44, "English"),
    ("9780380973651", "American Gods",                  "Neil Gaiman",            "William Morrow",      "Fantasy",            2001, "https://covers.openlibrary.org/b/isbn/9780380973651-L.jpg", "Old gods battle new ones in modern America.",                                    "mythology,america,gods",                      465,  4.11, "English"),
    ("9780756404079", "The Name of the Wind",           "Patrick Rothfuss",       "DAW Books",           "Fantasy",            2007, "https://covers.openlibrary.org/b/isbn/9780756404079-L.jpg", "A legendary wizard recounts his extraordinary life.",                            "magic,music,legend",                          662,  4.55, "English"),
    ("9780765311788", "Mistborn",                       "Brandon Sanderson",      "Tor Books",           "Fantasy",            2006, "https://covers.openlibrary.org/b/isbn/9780765311788-L.jpg", "A thief and her crew plan to overthrow an immortal ruler.",                      "magic,heist,revolution",                      541,  4.44, "English"),
    ("9780765326386", "Words of Radiance",              "Brandon Sanderson",      "Tor Books",           "Fantasy",            2014, "https://covers.openlibrary.org/b/isbn/9780765326386-L.jpg", "A war-weary soldier and a scholar seek truth in a world of storms.",             "epic fantasy,magic system,war",              1088,  4.76, "English"),
    ("9780375826696", "Eragon",                         "Christopher Paolini",    "Knopf",               "Fantasy",            2003, "https://covers.openlibrary.org/b/isbn/9780375826696-L.jpg", "A farm boy discovers a dragon egg and becomes a Dragon Rider.",                  "dragons,magic,adventure",                     503,  3.87, "English"),
    ("9780553588941", "The Lies of Locke Lamora",       "Scott Lynch",            "Bantam Spectra",      "Fantasy",            2006, "https://covers.openlibrary.org/b/isbn/9780553588941-L.jpg", "A gentleman thief navigates a complex criminal underworld.",                     "heist,crime,magic",                           752,  4.27, "English"),
    ("9780060853983", "Good Omens",                     "Terry Pratchett",        "William Morrow",      "Fantasy",            1990, "https://covers.openlibrary.org/b/isbn/9780060853983-L.jpg", "An angel and demon team up to prevent the apocalypse.",                          "comedy,apocalypse,heaven vs hell",            383,  4.25, "English"),
    ("9780765326393", "The Stormlight Archive",         "Brandon Sanderson",      "Tor Books",           "Fantasy",            2014, "https://covers.openlibrary.org/b/isbn/9780765326393-L.jpg", "Humanity fights the Voidbringers in an epic storm-swept world.",                 "epic fantasy,war,magic",                     1328,  4.71, "English"),
]


def seed():
    with app.app_context():
        print("Seeding categories...")
        cat_map = {}
        for cat_name in CATEGORIES:
            cat = Category.query.filter_by(name=cat_name).first()
            if not cat:
                cat = Category(name=cat_name)
                db.session.add(cat)
                db.session.flush()
            cat_map[cat_name] = cat.id

        db.session.commit()
        print(f"  ✅ {len(cat_map)} categories ready")

        print("Seeding books...")
        added = 0
        skipped = 0
        for (isbn, title, author, publisher, cat_name, year,
             cover, description, tags, pages, rating, language) in BOOKS:

            # Skip if ISBN already exists (primary unique constraint)
            if Book.query.filter_by(isbn=isbn).first():
                skipped += 1
                continue

            # Skip if title already exists
            if Book.query.filter_by(title=title).first():
                skipped += 1
                continue

            try:
                book = Book(
                    isbn             = isbn,
                    title            = title,
                    author           = author,
                    publisher        = publisher,
                    category_id      = cat_map.get(cat_name),
                    year_published   = year,
                    cover_image      = cover,
                    description      = description,
                    tags             = tags,
                    pages            = pages,
                    rating           = rating,
                    language         = language,
                    total_copies     = 3,
                    available_copies = 3,
                )
                db.session.add(book)
                db.session.flush()   # catch constraint errors per book
                added += 1
            except Exception as e:
                db.session.rollback()
                print(f"  ❌ Skipped '{title}': {e}")

        db.session.commit()
        print(f"  ✅ {added} books added, {skipped} skipped (already existed)")
        print(f"\n🎉 Done! Your library now has {Book.query.count()} books.")


if __name__ == '__main__':
    seed()