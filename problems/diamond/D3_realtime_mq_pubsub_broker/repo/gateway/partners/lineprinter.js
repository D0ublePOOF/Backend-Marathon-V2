module.exports.lineprinter = command => ({
  op: 'publish', lane: command.channel, key: command.ticket, topic: command.subject,
  body: command.document
});
