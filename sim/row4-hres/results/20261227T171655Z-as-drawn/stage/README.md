The four members whose first fleet jobs never launched (ff v30 / v33, ss v30 / v36; ../cancel-log.txt) were re-run in ../stage-2/.
Their envelopes (report.json + batch receipt, each carrying its own klt-sim job id) are copied into the empty slots of
art/ here so `tables.py stage` reads one grid; ../stage-2/ keeps the originals and its batch-report.json.
