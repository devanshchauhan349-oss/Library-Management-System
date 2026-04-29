-- ============================================================
-- Sample seed data for Cloud Library Management System
-- ============================================================
USE library_db;

INSERT INTO books (isbn, title, author, publisher, category_id, year_published, total_copies, available_copies, description, tags, pages) VALUES
('978-0061965784','To Kill a Mockingbird','Harper Lee','Harper Perennial',1,1960,3,3,'A classic of modern American literature.','classic,fiction,drama',281),
('978-0451524935','1984','George Orwell','Signet Classics',1,1949,4,4,'Dystopian novel about totalitarianism.','dystopia,politics,classic',328),
('978-0743273565','The Great Gatsby','F. Scott Fitzgerald','Scribner',1,1925,2,2,'Jazz Age novel about the American Dream.','american,classic,romance',180),
('978-0062315007','The Alchemist','Paulo Coelho','HarperOne',1,1988,5,5,'Journey of self-discovery.','inspirational,adventure',208),
('978-0140449136','Crime and Punishment','Fyodor Dostoevsky','Penguin Classics',1,1866,2,2,'Psychological thriller set in St. Petersburg.','psychology,classic,crime',671),
('978-0307474278','The Road','Cormac McCarthy','Vintage',1,2006,2,2,'Post-apocalyptic father-son survival story.','apocalypse,fiction,drama',287),
('978-0062457714','Sapiens','Yuval Noah Harari','Harper',2,2011,4,4,'Brief history of humankind.','history,anthropology,nonfiction',443),
('978-1501156700','A Brief History of Time','Stephen Hawking','Bantam Books',3,1988,3,3,'Landmark volume in science writing.','physics,cosmology,science',212),
('978-0143127741','The Innovators','Walter Isaacson','Simon & Schuster',4,2014,2,2,'How a group of hackers created the digital revolution.','technology,history,biography',542),
('978-0385333481','The Hitchhiker''s Guide to the Galaxy','Douglas Adams','Del Rey',1,1979,3,3,'Comic science fiction series.','scifi,comedy,classic',193),
('978-0141439518','Pride and Prejudice','Jane Austen','Penguin Classics',1,1813,3,3,'Classic romantic novel.','romance,classic,british',432),
('978-0060850524','Brave New World','Aldous Huxley','Harper Perennial',1,1932,2,2,'Dystopian vision of the future.','dystopia,scifi,classic',311),
('978-0525559474','The Silent Patient','Alex Michaelides','Celadon Books',1,2019,4,4,'Psychological thriller about a famous painter.','thriller,mystery,psychological',368),
('978-1603580557','Atomic Habits','James Clear','Avery',6,2018,5,5,'Build good habits and break bad ones.','habits,selfhelp,productivity',320),
('978-0671027032','How to Win Friends','Dale Carnegie','Pocket Books',6,1936,3,3,'Timeless guide on influencing people.','selfhelp,communication,classic',291);
