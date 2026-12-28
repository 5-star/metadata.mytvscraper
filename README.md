# MyTvScraper

A Kodi TV show scraper: Kodi's official TMDb scraper (`metadata.tvshows.themoviedb.org.python`, which it uses) with another rule for the title.

- TV shows made in the languages chosen in the settings keep their original title.
- All the others get the English one.
- The article goes to the end: "Strada, La", "Leopard, The" (The, A, An, La, Le, Les; the others stay at the start).

The languages are the only setting here. Everything else (search, plot, cast, pictures, ratings...) is the official scraper,
with its own settings. Needs Kodi 21 or later.
