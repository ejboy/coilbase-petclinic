package pvrlabs.coilbase.samples.petclinic.vet;

import java.util.Map;
import io.avaje.http.api.Controller;
import io.avaje.http.api.Get;
import io.avaje.jex.http.Context;
import pvrlabs.coilbase.samples.petclinic.Views;

@Controller
public final class VetController {
    private final VetRepository vets;
    private final Views views;

    public VetController(VetRepository vets, Views views) {
        this.vets = vets;
        this.views = views;
    }
    @Get("/vets.html")
    public void list(Context context) {
        int page;
        try { page = Integer.parseInt(context.queryParam("page", "1")); }
        catch (NumberFormatException exception) { context.writeEmpty(400); return; }
        if (page < 1) {
            context.redirect("/vets.html?page=1");
            return;
        }
        var found = vets.findAll(page);
        if (found.isEmpty()) {
            context.redirect("/vets.html?page=1");
            return;
        }
        var result = found.orElseThrow();
        views.render(context, "vets.jte", views.messages(context), Map.of("vets", result.content(),
                "page", page, "pages", result.totalPages()));
    }
    @Get("/vets")
    public void json(Context context) {
        var result = vets.findAll().stream().map(vet -> Map.of("id", vet.id(), "firstName", vet.firstName(),
                "lastName", vet.lastName(), "specialties", vet.specialties().stream()
                        .map(specialty -> Map.of("id", specialty.id(), "name", specialty.name(), "new", false)).toList(),
                "nrOfSpecialties", vet.specialties().size(), "new", false)).toList();
        context.json(Map.of("vetList", result));
    }
}
