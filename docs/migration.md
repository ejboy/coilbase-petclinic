# From Spring PetClinic to CoilBase

The [Spring PetClinic reference](https://github.com/spring-projects/spring-petclinic/tree/500158f732419217507c7656904b8e6aa1bcc0d6)
and this [CoilBase](https://github.com/PVRLabs/coilbase) port let you follow
the same request through two Java applications. Start with a workflow you
know, then compare where each application makes its decisions.

| Workflow | Spring PetClinic | CoilBase PetClinic |
| --- | --- | --- |
| Submit an owner form | Spring MVC binding and validation | [Annotated routes, explicit form handling and JTE](#routes-and-forms) |
| Save a change | Spring transactions and JPA | [Service transactions and bound SQL](#persistence-and-transactions) |
| Display pets and visits | Ordered JPA collections | [Load related rows together](#loading-related-rows) |
| List vets | Two `@Cacheable` repository methods | [Two `findAll` methods backed by Caffeine](#replacing-cacheable-with-caffeine) |

The [shared contract](../contract/README.md) gave us a way to change the
implementation in stages. It checks responses, redirects, committed rows and
persistence after restart. A page can pass those checks while issuing a query
per row, so we also counted SQL statements as the port evolved.

## Wiring and configuration

`PetClinicApplication` constructs the datasource, repositories, service and controllers. The [Avaje HTTP Jex generator](https://avaje.io/http/) creates route adapters at compile time from controller annotations. Controllers decode and validate form input, call the service, and render precompiled JTE templates. Templates replace Thymeleaf in this example; CoilBase does not require JTE.

The first port read environment variables directly. In the 0.5.0 port,
[AppConfig](../src/main/java/pvrlabs/coilbase/samples/petclinic/AppConfig.java)
uses CoilBase's `ConfigProperties` before opening the pool. Existing environment
names still work. One change matters to operators. A misspelled secure-cookie
setting used to silently select `false`. Now only lowercase `true` and `false`
are accepted. See [startup settings](../README.md#startup-settings) for
precedence and defaults.

## Routes and forms

Spring's owner controller uses Spring MVC mappings, model binding and validation. In [OwnerController.java](../src/main/java/pvrlabs/coilbase/samples/petclinic/owner/OwnerController.java), `@Get("/owners/find")` maps the search form and `@Post("/owners/new")` handles creation. The Avaje HTTP annotation processor generates route adapters that are registered with Jex. The handler reads fields with `Requests.field`, checks CSRF through `Sessions`, calls `OwnerForm.errors`, then either renders the form or redirects to the new owner. It explicitly sets status 200 for an invalid form because generated POST routes otherwise default to 201. This exposes the request flow, but requires code for binding, validation, status and session handling that Spring MVC normally supplies.

## Persistence and transactions

Spring's JPA model maps relationships and its repository infrastructure supplies persistence operations. Here [OwnerRepository.java](../src/main/java/pvrlabs/coilbase/samples/petclinic/owner/OwnerRepository.java) defines the search SQL, binds parameters and maps each result to an `Owner`. It escapes SQL LIKE wildcards before adding the prefix wildcard. The query and pagination are visible, but mapping and relationship loading are application code.

[ClinicService.java](../src/main/java/pvrlabs/coilbase/samples/petclinic/owner/ClinicService.java) makes each write boundary explicit with `db.transactional`, for example `db.transactional(() -> owners.insert(form))`. Repository calls within that boundary participate in the transaction; failures roll it back. The database unique constraint handles duplicate pet names under concurrent writes. Explicit boundaries make the write scope easy to find, but developers must choose and test them rather than relying on Spring's transaction annotations and persistence context.

## Loading related rows

The first JDBC version followed the object graph literally. For each pet it
loaded visits, and for each vet it loaded specialties. That kept each query
short but made the number of round trips depend on the number of objects.

**Owners.** Spring eagerly loads pets by name and visits by date. With 13
pets, the first port issued 15 statements on H2. One selected the owner,
one selected the pets and 13 selected visits. Now
[VisitRepository](../src/main/java/pvrlabs/coilbase/samples/petclinic/owner/VisitRepository.java)
joins visits to pets filtered by owner ID. The service attaches each group
to its pet, including an empty list for pets without visits. The same example
takes three statements. An owner without pets takes two. IDs break ordering
ties, and the service's write transactions stay unchanged.

**Vets.** The [original repository](https://github.com/ejboy/coilbase-petclinic/blob/1d479fc89a6d712ee1f57caf17a5fe27561fa21e/src/main/java/pvrlabs/coilbase/samples/petclinic/vet/VetRepository.java)
issued seven queries for six vets. The [batched version](https://github.com/ejboy/coilbase-petclinic/blob/6b6b9908a5e482555253a674d86aa4d20bb642d9/src/main/java/pvrlabs/coilbase/samples/petclinic/vet/VetRepository.java)
selects vets first, then binds their IDs in one specialty query. Selecting
the page first keeps a vet with two specialties from taking two slots.
The full list takes two queries. A nonempty HTML page also needs a count.

## Replacing @Cacheable with Caffeine

**Availability** — PetClinic on CoilBase 0.5.0-SNAPSHOT.

The [original benchmark](../benchmark/README.md) gave us a reason to
revisit this endpoint. Spring served vet JSON faster than the first port.
When we traced both requests, we found that Spring could skip SQL entirely
on a repeat request. Batching had only changed the cost of a database read.

Spring's [VetRepository](https://github.com/spring-projects/spring-petclinic/blob/500158f732419217507c7656904b8e6aa1bcc0d6/src/main/java/org/springframework/samples/petclinic/vet/VetRepository.java)
declares two cached operations, shown here with just the caching annotations.

```java
@Cacheable("vets")
Collection<Vet> findAll();

@Cacheable("vets")
Page<Vet> findAll(Pageable pageable);
```

The port already used Caffeine for sessions. We gave
[VetRepository](../src/main/java/pvrlabs/coilbase/samples/petclinic/vet/VetRepository.java)
its own caches and kept the two operations recognizable.

```java
public List<Vet> findAll() {
    return allVets.get("vets", key -> loadAll());
}

public Optional<VetPage> findAll(int page) {
    return Optional.ofNullable(pages.get(page, this::loadPage));
}
```

Caffeine calls the loader on a miss. The loader runs bound SQL through the
shared CoilBase `RepositoryContext`. On a hit the controller gets the saved
value directly. The controller redirects nonpositive page numbers before
calling the repository. For a page beyond the last one, the loader returns
`null` after the count query. Caffeine leaves that key out of the cache and
the repository exposes `Optional.empty()`. Page one of an empty directory
is still a valid result.

The application constructs one repository at startup so
successive requests use the same caches.

Three decisions matter when adapting this pattern.

- **Cache the complete result.** The previous HTML controller called
  `count()` on every request. [VetPage](../src/main/java/pvrlabs/coilbase/samples/petclinic/vet/VetPage.java)
  carries both the rows and total pages. The one-based page number is enough
  for a key because the page size and ordering are fixed. Include any variable
  sort, size or filter in the key if you add one.
- **Share immutable data.** The result lists and each vet's specialties are
  immutable. The controller still renders HTML in the request's language
  or builds JSON. Locale and session state stay out of the cache.
- **Decide how long stale data is acceptable.** PetClinic has no vet edit
  route. Each process keeps one full list and at most 32 page entries,
  expiring ten minutes after each write to the cache. These are sample
  choices. External edits can appear at different times on different pages.
  If vet writes are added, invalidate both caches after commit and consider
  how other processes will learn about the change.

The [repository tests](../src/test/java/pvrlabs/coilbase/samples/petclinic/owner/ClinicServiceTest.java)
counted two statements for a cold full list and three for a cold nonempty
page on H2 and PostgreSQL. Repeating either read issued **zero SQL statements**.
In a [local H2 experiment](../benchmark/snapshots/0.5.0/README.md#vet-cache-experiment),
median repeat latency for vet JSON fell from 1.59 to 0.95 ms. First requests
still paid the cost of loading data. This is an application recipe for
read-only reference data. Owner, pet and visit reads remain uncached.

## Application responsibilities

The application configures HikariCP. CoilBase closes the primary datasource at shutdown. It validates fields, decodes URL-encoded forms and resolves English or Spanish from `Accept-Language`. A bounded, process-local session holds CSRF tokens and one-use flash messages. Sessions do not survive restart or work across instances. Cookie security defaults to enabled; use the local HTTP override only for development.

The port returns 404 for absent owner or pet resources and ignores submitted IDs when selecting update targets. It supports fewer locales than Spring and does not implement Actuator or WebJar endpoints. Flash can be consumed by a different page before the redirect target. These differences and the absence of authentication matter when adapting the sample. Database-backed readiness can occur later than an HTTP root response, because the datasource is initialized on demand.
