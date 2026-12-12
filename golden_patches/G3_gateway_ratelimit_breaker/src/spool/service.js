const { tariffDesk } = require('./tariffDesk');
const { jobForm, runForm, name, reject } = require('./forms');
const { Book, view } = require('./book');
const { print } = require('./press');

function makeSpool(options) {
  const desk = tariffDesk(options.tariffs, options.rates);
  const books = new Map();
  function open(key) {
    if (!books.has(key)) books.set(key,new Book());
    const book = books.get(key);
    book.refresh(options.now());
    return book;
  }
  return {
    deposit(key, req, legacy) {
      const form = jobForm(req.body,desk,legacy);
      const at = options.now();
      const quote = () => desk.priced(form.rows,req,legacy,at);
      return [200,open(key).file(form,legacy,quote,at)];
    },
    read(key, req) {
      return [200,view(open(key).get(name(req.params.ref)))];
    },
    void(key, req) {
      return [200,open(key).void(name(req.body?.job))];
    },
    async run(key, req) {
      const form = runForm(req.body);
      const book = open(key);
      const prior = book.runReceipts.get(form.sheet);
      if (prior) {
        if (prior.budget !== form.budget) reject(409,'CHANGED_RUN');
        return [200,prior.receipt];
      }
      if (book.active) {
        if (book.active.sheet === form.sheet && book.active.budget === form.budget) return book.active.pending;
        reject(409,'PRESS_BUSY');
      }
      const job = book.next(options.now(),form.budget);
      if (!job) return [200,{sheet:form.sheet,idle:true}];
      const active = {...form};
      book.active = active;
      active.pending = print(options,book,key,job,form,req).finally(() => {
        book.active = null;
      });
      return active.pending;
    },
  };
}
module.exports = { makeSpool };
