package office;

import office.wire.Failure;

record VersionRequest(String code, int before, int after) {
    static VersionRequest read(String[] path) {
        int before = Integer.parseInt(path[5]);
        int after = Integer.parseInt(path[6]);
        if (before < 1 || after < before) throw new Failure(400, "Invalid edition range");
        return new VersionRequest(path[3], before, after);
    }
}
