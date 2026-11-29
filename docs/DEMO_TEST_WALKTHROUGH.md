# IAS V1.5 end-to-end test: fictional data only

1. Extract the ZIP, run `START_IAS_WINDOWS.bat`, and open `127.0.0.1:8501`.
2. Confirm the approved welcome screen, logo, lower-right decoration without text, and Personal/Business selections.
3. Create a Personal profile. Choose **All of the above**. Save and check the greeting on Dashboard.
4. Open Start Analysis, choose the supplied `IAS/sample_data/IAS_Personal_Demo_115.xlsx` (Transactions sheet). Keep local saving checked. Analyze.
5. **Expected:** 115 accepted, 0 invalid, 0 duplicates; Money in $16,127.75; Money out $13,959.51; Net $2,168.24. Without previous saved feedback, the demo currently flags 21 records.
6. Review the chart, spending categories, and the first Smart Insight. Click Ask IAS (do not send real data without consent).
7. Open Review & Corrections, choose a category for a non-sensitive Uncategorized transaction, apply the correction, and optionally remember it. Verify it no longer needs review; loan/transfer safeguards remain.
8. Open Budget Planner. Enter **fictional** monthly income and category values, save with approval, and download the budget Excel file. Restart IAS and confirm it is still there.
9. Open Reports. Download PDF, Excel and CSV. Check the actual floral IAS logo, formatting, figures and included review rows.
10. Add/switch to Business, complete profile, import `IAS/sample_data/IAS_Business_Demo_39.xlsx`. **Expected:** 39 accepted, 0 invalid, 0 duplicates; $9,989.61 in, $9,532.25 out, $457.36 net.
11. Return to Personal. Confirm the saved Personal budget and dataset are separate from Business.
12. Verify My Profile edits persist. Confirm Ask IAS responds in guided mode and optionally with the OpenAI API once configured.
13. Take fictional-data screenshots for GitHub and the class report.

**Troubleshooting:** If the first browser page is the dashboard rather than welcome, a previous saved workspace exists in `%USERPROFILE%\.ias_pilot\local_data`. Do not delete real stored information casually; test with a backup if you want to re-run onboarding from scratch. If Ask IAS shows guided help only, check your private Streamlit secrets configuration. The test does not require paid AI credits.
