"""Library catalogue, hostel occupancy, and transport allocations at scale."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.college_admin.hostel_admin_models import (
    HostelAllocation,
    HostelAllocationStatus,
    HostelBed,
    HostelBedStatus,
    HostelBlock,
    HostelBuilding,
    HostelRoom,
)
from app.modules.college_admin.library_admin_models import LibraryBookCopyRecord, LibraryCatalogueEntry, LibraryMembershipReference
from app.modules.demo.constants import (
    BOOK_AUTHORS,
    BOOK_PUBLISHERS,
    BOOK_SUBJECTS,
    BOOK_TITLE_STEMS,
    DEMO_ACADEMIC_YEAR,
    DEMO_SEMESTER,
)
from app.modules.demo.scale import resolve_demo_scale
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert, fake_isbn13, safe_insert
from app.modules.hostel.hostel_enums import HostelApplicationStatus
from app.modules.hostel.hostel_models import HostelApplication, HostelRoomAllocation
from app.modules.hostel.hostel_portal_enums import HostelCategory, HostelOperatingStatus
from app.modules.hostel.infrastructure_models import HostelFloor, InstitutionHostel
from app.modules.hostel.resident_models import HostelResident, HostelResidentStatus
from app.modules.library.library_enums import LibraryCirculationStatus, LibraryCopyCondition, LibraryCopyStatus, LibraryFineStatus
from app.modules.library.library_models import LibraryCatalogItem, LibraryCirculation, LibraryCopy, LibraryFine
from app.modules.transport.transport_models import (
    TransportAllocation,
    TransportNotification,
    TransportRoute,
    TransportStop,
)

_RNG = Random(77)

_HOSTELS = (
    ("VH1", "Vishwakarma Boys Hostel", HostelCategory.BOYS, 480),
    ("GH1", "Ganga Girls Hostel", HostelCategory.GIRLS, 420),
    ("IH1", "International Hostel", HostelCategory.INTERNATIONAL, 240),
    ("RH1", "Research Scholars Residence", HostelCategory.MIXED, 180),
)


async def seed_campus_ops(ctx: DemoSeedContext) -> None:
    scale = ctx.scale or resolve_demo_scale("enterprise")
    await _seed_library(ctx, titles=scale.library_catalog_titles, copies_per=scale.copies_per_title)
    await _seed_hostels(ctx, room_target=scale.hostel_rooms)
    await _seed_transport(ctx, vehicles=scale.transport_vehicles)


async def _seed_library(ctx: DemoSeedContext, *, titles: int, copies_per: int) -> None:
    tenant_id = ctx.tenant.id
    existing = await LibraryCatalogItem.find(Eq(LibraryCatalogItem.tenant_id, tenant_id)).count()
    if existing >= max(titles * 0.9, 50):
        return

    catalog: list[LibraryCatalogItem] = []
    copies: list[LibraryCopy] = []
    admin_entries: list[LibraryCatalogueEntry] = []
    admin_copies: list[LibraryBookCopyRecord] = []
    start = existing
    for i in range(start, titles):
        book_id = f"GHIT-BK-{i+1:05d}"
        subject = BOOK_SUBJECTS[i % len(BOOK_SUBJECTS)]
        title = f"{BOOK_TITLE_STEMS[i % len(BOOK_TITLE_STEMS)]} {subject}"
        catalog.append(
            LibraryCatalogItem(
                tenant_id=tenant_id,
                book_id=book_id,
                isbn13=fake_isbn13(i + 1),
                title=title,
                authors=[BOOK_AUTHORS[i % len(BOOK_AUTHORS)]],
                publisher=BOOK_PUBLISHERS[i % len(BOOK_PUBLISHERS)],
                publication_year=1998 + (i % 27),
                language="English",
                category=subject,
                subject=subject,
                academic_classification="UG",
                keywords=[subject, "DEMO"],
                description="Fictional catalogue title for GHIT demo library.",
                primary_library_code="CENTRAL",
                published=True,
            )
        )
        admin_entries.append(LibraryCatalogueEntry(tenant_id=tenant_id, book_id=book_id, branch_code="MAIN"))
        for copy_idx in range(1, copies_per + 1):
            copy_id = f"{book_id}-C{copy_idx}"
            barcode = f"GHIT{i+1:06d}{copy_idx}"
            issued = i % 11 == 0 and copy_idx == 1
            copies.append(
                LibraryCopy(
                    tenant_id=tenant_id,
                    copy_id=copy_id,
                    book_id=book_id,
                    barcode=barcode,
                    branch_code="MAIN",
                    shelf_location_code=f"SH-{subject[:3].upper()}-{(i % 40) + 1}",
                    condition=LibraryCopyCondition.GOOD,
                    status=LibraryCopyStatus.ISSUED if issued else LibraryCopyStatus.AVAILABLE,
                )
            )
            admin_copies.append(
                LibraryBookCopyRecord(
                    tenant_id=tenant_id,
                    copy_id=copy_id,
                    book_id=book_id,
                    barcode=barcode,
                    accession_number=f"ACC-{i+1:06d}-{copy_idx}",
                    branch_code="MAIN",
                    shelf_location_code=f"SH-{subject[:3].upper()}-{(i % 40) + 1}",
                )
            )

    await chunked_insert(LibraryCatalogItem, catalog)
    await chunked_insert(LibraryCopy, copies)
    await chunked_insert(LibraryCatalogueEntry, admin_entries)
    await chunked_insert(LibraryBookCopyRecord, admin_copies)

    if ctx.student_users and await LibraryMembershipReference.find(Eq(LibraryMembershipReference.tenant_id, tenant_id)).count() < 50:
        members: list[LibraryMembershipReference] = []
        for i, student in enumerate(ctx.student_users):
            members.append(
                LibraryMembershipReference(
                    tenant_id=tenant_id,
                    membership_number=f"LIB-{i+1:06d}",
                    member_user_id=student.id,
                    member_type="student",
                    branch_code="MAIN",
                    borrowing_limit=5,
                    status="active",
                    activated_on=date.today() - timedelta(days=200),
                    expires_on=date.today() + timedelta(days=400),
                )
            )
        await chunked_insert(LibraryMembershipReference, members)

    if ctx.student_users and await LibraryCirculation.find(Eq(LibraryCirculation.tenant_id, tenant_id)).count() < 20:
        issued_copies = [c for c in copies if c.status == LibraryCopyStatus.ISSUED][: min(400, len(ctx.student_users))]
        circulations: list[LibraryCirculation] = []
        fines: list[LibraryFine] = []
        now = utcnow()
        for i, copy in enumerate(issued_copies):
            student = ctx.student_users[i % len(ctx.student_users)]
            overdue = i % 5 == 0
            due = (now - timedelta(days=12)).date() if overdue else (now + timedelta(days=8)).date()
            circ_id = f"CIR-{i+1:06d}"
            circulations.append(
                LibraryCirculation(
                    tenant_id=tenant_id,
                    circulation_id=circ_id,
                    student_user_id=student.id,
                    book_id=copy.book_id,
                    copy_id=copy.copy_id,
                    branch_code="MAIN",
                    membership_number=f"LIB-{(i % len(ctx.student_users)) + 1:06d}",
                    title=copy.book_id,
                    issued_at=now - timedelta(days=18),
                    due_at=due,
                    status=LibraryCirculationStatus.OVERDUE if overdue else LibraryCirculationStatus.ACTIVE,
                )
            )
            if overdue:
                fines.append(
                    LibraryFine(
                        tenant_id=tenant_id,
                        fine_id=f"FINE-{i+1:06d}",
                        student_user_id=student.id,
                        circulation_id=circ_id,
                        book_id=copy.book_id,
                        copy_id=copy.copy_id,
                        branch_code="MAIN",
                        amount=50.0,
                        balance=50.0,
                        reason="DEMO overdue circulation",
                        status=LibraryFineStatus.OPEN,
                    )
                )
        await chunked_insert(LibraryCirculation, circulations)
        await chunked_insert(LibraryFine, fines)


async def _seed_hostels(ctx: DemoSeedContext, *, room_target: int) -> None:
    tenant_id = ctx.tenant.id
    existing_rooms = await HostelRoom.find(Eq(HostelRoom.tenant_id, tenant_id)).count()
    if existing_rooms >= max(room_target * 0.8, 40):
        return

    rooms_per_hostel = max(room_target // len(_HOSTELS), 20)
    buildings: list[HostelBuilding] = []
    blocks: list[HostelBlock] = []
    floors: list[HostelFloor] = []
    rooms: list[HostelRoom] = []
    beds: list[HostelBed] = []

    for hostel_code, name, category, capacity in _HOSTELS:
        if await InstitutionHostel.find_one(Eq(InstitutionHostel.tenant_id, tenant_id), Eq(InstitutionHostel.hostel_code, hostel_code)) is None:
            await safe_insert(
                InstitutionHostel(
                    tenant_id=tenant_id,
                    hostel_code=hostel_code,
                    name=name,
                    category=category,
                    campus_id=ctx.main_campus_id,
                    configured_capacity=capacity,
                    operating_status=HostelOperatingStatus.ACTIVE,
                )
            )
        building_code = f"{hostel_code}-A"
        if await HostelBuilding.find_one(Eq(HostelBuilding.tenant_id, tenant_id), Eq(HostelBuilding.building_code, building_code)) is None:
            buildings.append(
                HostelBuilding(
                    tenant_id=tenant_id,
                    hostel_code=hostel_code,
                    building_code=building_code,
                    name=f"{name} Block A",
                    campus_id=ctx.main_campus_id,
                )
            )
        block_code = "W1"
        if await HostelBlock.find_one(
            Eq(HostelBlock.tenant_id, tenant_id),
            Eq(HostelBlock.building_code, building_code),
            Eq(HostelBlock.block_code, block_code),
        ) is None:
            blocks.append(
                HostelBlock(
                    tenant_id=tenant_id,
                    hostel_code=hostel_code,
                    building_code=building_code,
                    block_code=block_code,
                    name="Wing 1",
                )
            )
        for floor_no in range(1, 5):
            floor_id = f"F{floor_no}"
            floors.append(
                HostelFloor(
                    tenant_id=tenant_id,
                    hostel_code=hostel_code,
                    building_code=building_code,
                    floor_id=floor_id,
                    floor_number=floor_no,
                    name=f"Floor {floor_no}",
                    sort_order=floor_no,
                )
            )
        for idx in range(rooms_per_hostel):
            floor_no = 1 + (idx % 4)
            room_code = f"{floor_no}{idx % 30 + 10:02d}-{hostel_code[-1]}"
            rooms.append(
                HostelRoom(
                    tenant_id=tenant_id,
                    hostel_code=hostel_code,
                    building_code=building_code,
                    block_code=block_code,
                    floor_id=f"F{floor_no}",
                    floor_label=str(floor_no),
                    room_code=room_code,
                    room_type="triple",
                    capacity=3,
                    bed_capacity=3,
                )
            )
            for bed_no in range(1, 4):
                bed_id = f"{hostel_code}-{room_code}-B{bed_no}"
                beds.append(
                    HostelBed(
                        tenant_id=tenant_id,
                        hostel_code=hostel_code,
                        bed_id=bed_id,
                        building_code=building_code,
                        block_code=block_code,
                        room_code=room_code,
                        bed_label=f"Bed {bed_no}",
                        status=HostelBedStatus.AVAILABLE,
                    )
                )

    if buildings:
        await chunked_insert(HostelBuilding, buildings)
    if blocks:
        await chunked_insert(HostelBlock, blocks)
    if floors:
        await chunked_insert(HostelFloor, floors)
    if rooms:
        await chunked_insert(HostelRoom, rooms)
    if beds:
        await chunked_insert(HostelBed, beds)

    persisted_beds = await HostelBed.find(Eq(HostelBed.tenant_id, tenant_id), Eq(HostelBed.status, HostelBedStatus.AVAILABLE)).to_list()
    if not ctx.student_users or not persisted_beds:
        return
    occupy = min(int(len(persisted_beds) * 0.72), len(ctx.student_users))
    allocations: list[HostelAllocation] = []
    portal_allocs: list[HostelRoomAllocation] = []
    residents: list[HostelResident] = []
    applications: list[HostelApplication] = []
    today = date.today()
    now = utcnow()
    occupied_ids: list[str] = []
    for i in range(occupy):
        bed = persisted_beds[i]
        student = ctx.student_users[i]
        alloc_id = f"HAL-{i+1:06d}"
        occupied_ids.append(bed.bed_id)
        allocations.append(
            HostelAllocation(
                tenant_id=tenant_id,
                allocation_id=alloc_id,
                student_user_id=student.id,
                hostel_code=bed.hostel_code,
                bed_id=bed.bed_id,
                building_code=bed.building_code,
                block_code=bed.block_code,
                room_code=bed.room_code,
                bed_label=bed.bed_label,
                status=HostelAllocationStatus.ACTIVE,
                start_date=today - timedelta(days=40),
                expected_end_date=today + timedelta(days=280),
                checked_in_at=now - timedelta(days=38),
                actor_id=ctx.admin.id,
            )
        )
        portal_allocs.append(
            HostelRoomAllocation(
                tenant_id=tenant_id,
                student_user_id=student.id,
                allocation_id=alloc_id,
                hostel_name=bed.hostel_code or "VH1",
                block=bed.block_code,
                room_number=bed.room_code,
                bed_label=bed.bed_label,
                fee_amount=45000,
                effective_from=today - timedelta(days=40),
            )
        )
        residents.append(
            HostelResident(
                tenant_id=tenant_id,
                resident_id=f"RES-{i+1:06d}",
                student_user_id=student.id,
                allocation_id=alloc_id,
                hostel_code=bed.hostel_code,
                building_code=bed.building_code,
                block_code=bed.block_code,
                room_code=bed.room_code,
                bed_id=bed.bed_id,
                bed_label=bed.bed_label,
                status=HostelResidentStatus.CHECKED_IN,
                accommodation_start=today - timedelta(days=40),
                checked_in_at=now - timedelta(days=38),
                keys_issued=["room-key"],
                room_condition_ack=True,
            )
        )
        applications.append(
            HostelApplication(
                tenant_id=tenant_id,
                student_user_id=student.id,
                application_id=f"HAPP-{i+1:06d}",
                academic_year_label=DEMO_ACADEMIC_YEAR,
                semester_label=DEMO_SEMESTER,
                preferred_hostel_code=bed.hostel_code,
                preferred_room_type="triple",
                status=HostelApplicationStatus.COMPLETED,
                allocation_id=alloc_id,
            )
        )

    waitlisted = ctx.student_users[occupy : occupy + min(120, max(0, len(ctx.student_users) - occupy))]
    for j, student in enumerate(waitlisted):
        applications.append(
            HostelApplication(
                tenant_id=tenant_id,
                student_user_id=student.id,
                application_id=f"HAPP-W-{j+1:05d}",
                academic_year_label=DEMO_ACADEMIC_YEAR,
                semester_label=DEMO_SEMESTER,
                preferred_hostel_code="VH1",
                preferred_room_type="triple",
                status=HostelApplicationStatus.WAITLISTED,
            )
        )

    await chunked_insert(HostelAllocation, allocations)
    await chunked_insert(HostelRoomAllocation, portal_allocs)
    await chunked_insert(HostelResident, residents)
    await chunked_insert(HostelApplication, applications)
    for offset in range(0, len(occupied_ids), 400):
        batch = occupied_ids[offset : offset + 400]
        await HostelBed.get_motor_collection().update_many(
            {"tenant_id": tenant_id, "bed_id": {"$in": batch}},
            {"$set": {"status": HostelBedStatus.ALLOCATED.value}},
        )


async def _seed_transport(ctx: DemoSeedContext, *, vehicles: int) -> None:
    tenant_id = ctx.tenant.id
    existing_routes = await TransportRoute.find(Eq(TransportRoute.tenant_id, tenant_id)).to_list()
    route_count = max(8, vehicles // 4)
    routes: list[TransportRoute] = list(existing_routes)
    stops: list[TransportStop] = []
    cities = ("Peelamedu", "Gandhipuram", "Ukkadam", "Saibaba Colony", "Saravanampatti", "Hope College", "Sungam", "RS Puram")
    if len(existing_routes) < 8:
        new_routes: list[TransportRoute] = []
        for i in range(route_count):
            route_id = f"R{i+1:02d}"
            name = f"Route {i+1} — {cities[i % len(cities)]} to GHIT"
            fee = 12000 + (i % 6) * 1500
            new_routes.append(TransportRoute(tenant_id=tenant_id, route_id=route_id, name=name, fee_amount=fee))
            for seq in range(1, 6):
                stops.append(
                    TransportStop(
                        tenant_id=tenant_id,
                        stop_id=f"{route_id}-S{seq}",
                        route_id=route_id,
                        name=f"{cities[(i + seq) % len(cities)]} Stop {seq}",
                        sequence=seq,
                    )
                )
        await chunked_insert(TransportRoute, new_routes)
        await chunked_insert(TransportStop, stops)
        routes = await TransportRoute.find(Eq(TransportRoute.tenant_id, tenant_id)).to_list()

    if not routes or await TransportAllocation.find(Eq(TransportAllocation.tenant_id, tenant_id)).count() > 20:
        return

    capacity = vehicles * 40
    allocate = min(capacity, max(0, len(ctx.student_users) // 4))
    allocations: list[TransportAllocation] = []
    for i in range(allocate):
        route = routes[i % len(routes)]
        student = ctx.student_users[i]
        allocations.append(
            TransportAllocation(
                tenant_id=tenant_id,
                student_user_id=student.id,
                allocation_id=f"TAL-{i+1:06d}",
                route_id=route.route_id,
                route_name=route.name,
                pickup_stop=f"{route.route_id}-S1",
                drop_stop=f"{route.route_id}-S5",
                fee_amount=route.fee_amount,
            )
        )
    await chunked_insert(TransportAllocation, allocations)
    await safe_insert(
        TransportNotification(
            tenant_id=tenant_id,
            notification_id="TNOTE-001",
            route_id=routes[0].route_id if routes else None,
            title="DEMO: Morning fleet on schedule",
            body="Simulated transport notice. No real SMS was sent.",
        )
    )
    _ = _RNG
