package dispatch;

record ReceiptKey(String tenant, String ref, String feed) {
    static ReceiptKey forNotice(Notice n) {
        return new ReceiptKey(n.tenant(), n.ref(), n.topic());
    }
}
