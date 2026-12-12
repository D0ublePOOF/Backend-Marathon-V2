package office.model;

record ArchiveWindow(int firstRecord, int firstFile) {
    static ArchiveWindow before(VoteBook votes, Enclosures files) {
        return new ArchiveWindow(votes.view().size(), files.view().size());
    }

    ArchiveEntry commit(long revision, String operation, int round, String reference, String outcome,
                        VoteBook votes, Enclosures files) {
        return new ArchiveEntry(revision, operation, round, firstRecord, votes.view().size() - firstRecord,
            firstFile, files.view().size() - firstFile, reference, outcome);
    }
}
