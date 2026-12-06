Replication Project: 

Based off of: 
Infant Deaths After Texas’ 2021 Ban on Abortion in Early Pregnancy
Gemmill et al. 2024 
Published in JAMA Pediatrics

[Link to the full text.](https://pmc.ncbi.nlm.nih.gov/articles/PMC11197445/)

Files:
Scripts: 
repl_table_1 - script that cleans data and produces table 1 (summary stats)
repl_table_2 - script that takes cleaned data and produces main synthetic control results (Table 2 and 3 in the presentation)
repl_table_4 - script that tabulates summary statistics on cause of death (briefly mentioned in presentation, Table 4 in the paper)

Analysis Folder: 
Contains result of analysis and figures (in Excel)

Data Folder: 
Contains raw and cleaned data.

**WIP FOR FINAL PROJECT EXTENSION**
Border: Notes, ban dates and helper script for the extension (see Border/README.md)
border_exposure - assigns ban-state counties to access groups by distance to an open state
border_clean - builds the state x group x year panel from WONDER county pulls (Data/Clean/border_panel.csv)
border_analysis - near-open vs other counties within ban states (results in Analysis/Border)
generalize_analysis - does the Texas finding hold in the other ban states? All US counties with 100k+ people, with an event study, a placebo test for Texas, distance checks and a within-Texas test of Border Patrol checkpoint counties (results in Analysis/Generalize)
